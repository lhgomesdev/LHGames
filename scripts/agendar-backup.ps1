<#
.SYNOPSIS
Agenda o backup diário do LHGames no Windows, sem precisar de administrador.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts\agendar-backup.ps1

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts\agendar-backup.ps1 -WhatIf
Mostra a tarefa sem criar nada.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts\agendar-backup.ps1 -Remover
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [switch]$Remover
)

$ErrorActionPreference = 'Stop'

$taskName = 'LHGames - Backup diário'
$root = Split-Path -Parent $PSScriptRoot
$api = Join-Path $root 'api'
# O pythonw não abre janela de console.
$python = Join-Path $api '.venv\Scripts\pythonw.exe'
$script = Join-Path $api 'backup.py'
$log = Join-Path $root 'backups\backup.log'

if ($Remover) {
    if (-not (Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue)) {
        Write-Host "A tarefa '$taskName' não existe."
    }
    elseif ($PSCmdlet.ShouldProcess($taskName, 'Remover tarefa agendada')) {
        Unregister-ScheduledTask -TaskName $taskName -TaskPath '\' -Confirm:$false
        Write-Host "Tarefa '$taskName' removida. Os backups já feitos continuam na pasta."
    }
    return
}

foreach ($file in $python, $script) {
    if (-not (Test-Path -LiteralPath $file)) {
        throw "Arquivo não encontrado: $file. Rode 'uv sync' na pasta api."
    }
}

# As novas tentativas ficam no backup.py: o Agendador só repete quando a tarefa não
# consegue iniciar, não quando o programa termina com erro.
$action = New-ScheduledTaskAction -Execute $python -WorkingDirectory $api `
    -Argument "`"$script`" --log `"$log`" --tentativas-extras 3"
$trigger = New-ScheduledTaskTrigger -Daily -At '12:00'
# Sem fuso, o horário segue sempre o relógio do PC.
$trigger.StartBoundary = (Get-Date '12:00').ToString('s')
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10)
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
# Interactive roda com a sessão aberta do usuário e por isso dispensa senha.
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$task = New-ScheduledTask -Action $action -Trigger $trigger -Settings $settings `
    -Principal $principal -Description 'Salva uma cópia do banco do LHGames em backups\.'

Write-Host "Tarefa:   $taskName (usuário $user)"
Write-Host "Comando:  `"$($action.Execute)`" $($action.Arguments)"
Write-Host "Pasta:    $($action.WorkingDirectory)"
Write-Host "Horário:  todo dia às 12:00, ou assim que o PC estiver ligado e com internet"

if ($PSCmdlet.ShouldProcess($taskName, 'Criar ou atualizar tarefa agendada')) {
    Register-ScheduledTask -TaskName $taskName -TaskPath '\' -InputObject $task -Force | Out-Null
    Write-Host "Tarefa agendada. O resultado de cada backup fica em $log"
}
