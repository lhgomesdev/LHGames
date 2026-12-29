# 🎮 LHGames

[![CI](https://github.com/lhgomesdev/LHGames/actions/workflows/ci.yml/badge.svg)](https://github.com/lhgomesdev/LHGames/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![LiteLLM](https://img.shields.io/badge/LiteLLM-1d1916?style=for-the-badge)
![Vue 3](https://img.shields.io/badge/Vue%203-4FC08D?style=for-the-badge&logo=vuedotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)
![Render](https://img.shields.io/badge/Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)

Biblioteca de jogos pessoal com curadoria por IA. Você cadastra jogos pela busca, pela Steam ou
conversando, e a IA sugere o próximo a jogar com base na sua biblioteca e em uma memória sobre o
seu gosto. **Ela só propõe: nada é salvo sem a sua confirmação.** Projeto pessoal, feito para um
único usuário.

![Escolhendo tempo e clima e recebendo a sugestão do próximo jogo](docs/sugestao.gif)

> Os GIFs são da demonstração, que roda só no navegador, com dados fictícios e respostas prontas no
> lugar da IA. Para abrir: `npm run dev -- --mode demo`, dentro de `web/`.

## ✨ Funcionalidades

- **O que jogo hoje?** Diga quanto tempo tem e o clima do dia. A sugestão sai da sua biblioteca e
  mostra em que se baseou.
- **Chat com propostas:** a IA monta cartões para adicionar jogos, atualizar status ou guardar uma
  memória, e você confirma ou ignora cada um.
- **Memória aprovada por você:** o que a IA sabe do seu gosto fica visível, editável e apagável.
- **Steam:** importação dos jogos e sincronização de horas e conquistas.
- **Avaliar:** cartões para deslizar e dar nota, no celular ou pelo teclado.
- **Gastos:** quanto pagou, limite mensal e custo por hora jogada.
- **Modo dev:** mostra o que a IA recebeu, as ferramentas que chamou e o tempo de cada etapa.

### Conversar e confirmar

![Confirmando os cartões propostos no chat e vendo o jogo na biblioteca](docs/chat.gif)

### Uma cor por aba

Visual de terminal: fonte monoespaçada, bordas retas e a arte dos jogos em ASCII. No Início, a cor
de destaque sai da própria arte do jogo.

![Biblioteca, Memórias e Gastos, cada tela com a sua cor](docs/abas.gif)

## 🚀 Rodar localmente

Requisitos: [uv](https://docs.astral.sh/uv/) e Node.js 22.18 ou mais novo. Banco, login, IGDB e
IA são opcionais: sem configurar nada, o app usa SQLite, dispensa login e busca jogos em uma
lista de exemplo. O chat precisa de um modelo de IA.

```powershell
# API: http://localhost:8000
cd api
Copy-Item .env.example .env
uv sync
uv run alembic upgrade head
uv run python seed.py    # opcional: biblioteca de exemplo
uv run uvicorn app.main:app --reload
```

```powershell
# Front, em outro terminal: http://localhost:5173
cd web
npm install
npm run dev
```

Testes e lint da API, dentro de `api/`:

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Testes do front, dentro de `web/`: `npm test`.

## 🔧 Configurar os serviços

As variáveis da API ficam em `api/.env` (modelo em `api/.env.example`), e as do front em
`web/.env.local`.

### Supabase (banco e login)

1. Crie um projeto e, em **Connect**, copie a URL do **Session pooler** para `DATABASE_URL`.
   A conexão direta usa IPv6, que o Render não alcança.
2. Em **Authentication > Users**, crie o seu usuário com e-mail e senha.
3. Depois, nas configurações de **Authentication**, desative novos cadastros.
4. Em **JWT Keys**, confira se a chave em uso é assimétrica (ES256 ou RS256). Se for o segredo
   legado, migre e faça a rotação: a API não aceita HS256.
5. Preencha `SUPABASE_URL` (`https://<projeto>.supabase.co`) e `OWNER_EMAIL` na API;
   no front, `VITE_SUPABASE_URL` e `VITE_SUPABASE_ANON_KEY` (a chave pública, nunca a secreta).

### IGDB (catálogo)

Registre um aplicativo no [console da Twitch](https://dev.twitch.tv/console/apps), do tipo
confidencial, e preencha `IGDB_CLIENT_ID` e `IGDB_CLIENT_SECRET`.

### Steam (importação, opcional)

1. Crie uma chave em <https://steamcommunity.com/dev/apikey> e coloque em `STEAM_API_KEY`.
2. Coloque em `STEAM_ID` o seu SteamID64, o número de 17 dígitos em "Detalhes da conta".

A chave precisa ser da mesma conta do `STEAM_ID`. Assim, a privacidade de jogos pode ficar em
"Privada".

O botão "Importar da Steam" aparece na Biblioteca e em Adicionar. Depois, horas e conquistas dos
jogos importados se atualizam ao abrir o app, no máximo a cada 6 horas. Status, nota e anotações
não mudam.

### Modelo de IA

`AI_MODEL` aceita qualquer modelo do [LiteLLM](https://docs.litellm.ai/docs/providers) com
suporte a tools, no formato `provedor/modelo` (ex.: `gemini/gemini-3.5-flash-lite`). A chave do
provedor vai em `AI_API_KEY`. Sem isso, o "o que jogo hoje" continua funcionando por regras.

## ☁️ Publicar no Render

1. Suba o repositório para o GitHub e, no Render, crie um **Blueprint** apontando para ele.
   O `render.yaml` define a API e o front.
2. Preencha os segredos pedidos: `DATABASE_URL`, `OWNER_EMAIL`, `IGDB_CLIENT_ID`,
   `IGDB_CLIENT_SECRET`, `AI_API_KEY` e, para importar da Steam, `STEAM_API_KEY` e `STEAM_ID`. O que é público já está no `render.yaml`.
3. Confira os endereços gerados. Se forem diferentes de `lhgames.onrender.com` e
   `lhgames-api.onrender.com`, corrija `CORS_ORIGINS` e `VITE_API_URL` no `render.yaml`.

O domínio próprio fica em `domains` no `render.yaml`, e também em `CORS_ORIGINS`. No DNS, crie um
CNAME do subdomínio para `lhgames.onrender.com`, sem proxy se usar a Cloudflare.

As migrations rodam sempre que a API inicia. No plano gratuito ela dorme após 15 minutos sem
uso, e o primeiro acesso depois disso demora cerca de um minuto.

## 💸 Gastos

Em **Gastos** você informa quanto pagou em cada jogo, DLC ou assinatura e vê o total, o gasto
por mês, o limite mensal e o custo por hora jogada. A Steam não informa o preço pago, então os
valores são digitados; "Preencher jogos sem valor" passa por um jogo de cada vez. Compras sem
data entram no total, mas não nos meses. Remover um jogo não apaga os gastos dele.

## 💾 Backup

O plano gratuito do Supabase não faz backup, então o PC guarda uma cópia do banco em `backups/`,
fora do Git. Ficam as 30 mais recentes.

```powershell
# Fazer agora, dentro de api/
uv run python backup.py

# Agendar todo dia às 12h, na raiz do projeto (-Remover cancela, -WhatIf só mostra)
powershell -ExecutionPolicy Bypass -File scripts\agendar-backup.ps1
```

Se o PC estiver desligado no horário, o backup roda quando você entrar no Windows com internet.
O resultado fica em `backups\backup.log`.

Para restaurar, aponte `DATABASE_URL` para um banco novo e vazio e rode, dentro de `api/`:

```powershell
uv run alembic upgrade head
uv run python restore.py ..\backups\lhgames-AAAA-MM-DD-HHMMSS.json.gz
```

O comando mostra o destino, pede confirmação e se recusa a mexer em um banco que já tem dados.

## 🏗️ Arquitetura

```
web/  Vue 3 + TypeScript
api/  FastAPI
  app/library   jogos, status, horas e notas
  app/catalog   busca na IGDB, com cache no banco
  app/steam     importação e sincronização de horas com a Steam
  app/achievements  conquistas da Steam
  app/spending  gastos com jogos e limite mensal
  app/memory    memórias sobre o seu gosto
  app/agent     chat, propostas e recomendação
```

- **Monolito modular:** é um usuário e um deploy. Os módulos se chamam por funções, sem a
  latência e as falhas de rede que serviços separados trariam.
- **Propostas:** a IA pode entender errado. O que ela quer gravar vira uma `Proposal`, e só a
  rota de confirmação altera os dados. A garantia está no código, não no prompt.
- **Recomendação:** a IA só escolhe entre jogos que já estão na biblioteca. Se ela falhar, a
  escolha sai por regras.
- **LiteLLM:** trocar de modelo é mudar uma variável de ambiente.
- **Postgres e SQLite:** produção usa o banco do Supabase; localmente, SQLite dispensa
  instalação. O CI testa as migrations em Postgres.
- **RLS sem policies:** o Supabase expõe as tabelas em uma API REST pública. A RLS bloqueia
  esse caminho, e só a API do projeto, dona das tabelas, acessa os dados.
