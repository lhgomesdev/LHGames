"""Ferramentas do chat. As de escrita só criam rascunhos de proposta, nunca alteram dados."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.proposals import dump_payload
from app.agent.schemas import AddGamePayload, UpdateGamePayload
from app.catalog import service as catalog
from app.catalog.schemas import CatalogGame
from app.library import service as library
from app.library.schemas import GameUpdate
from app.memory import service as memory
from app.memory.schemas import MemoryIn
from app.models import Game, GameStatus, Proposal, ProposalKind, ProposalStatus, PurchaseKind
from app.spending import service as spending
from app.spending.schemas import MAX_CENTS, PurchaseData, PurchaseDetails

LIBRARY_LIMIT = 30
TEXT_LIMIT = 200

ToolResult = dict[str, Any]


class ToolError(Exception):
    """Erro devolvido ao modelo para que ele se corrija."""


class SearchLibrary(BaseModel):
    query: str | None = Field(default=None, description="Parte do título")
    status: GameStatus | None = None


class NoArguments(BaseModel):
    pass


class SearchCatalog(BaseModel):
    query: str = Field(min_length=1, max_length=100, description="Título do jogo")


class PurchaseArgs(BaseModel):
    amount: float = Field(
        ge=0, le=MAX_CENTS / 100, description="Valor pago em reais. R$ 7,19 = 7.19; de graça = 0"
    )
    kind: Literal[PurchaseKind.GAME, PurchaseKind.DLC, PurchaseKind.MICROTRANSACTION] = Field(
        default=PurchaseKind.GAME,
        description="game é o jogo em si; dlc é expansão; microtransaction é compra dentro do jogo",
    )
    item_name: str | None = Field(
        default=None, max_length=300, description="Nome da DLC ou do item. Não use para o jogo"
    )
    store: str | None = Field(
        default=None, max_length=80, description="Loja, se o usuário disse. Ex.: Steam"
    )
    purchased_on: date | None = Field(
        default=None,
        description="AAAA-MM-DD, se o usuário disse. Sem o ano, use a data passada mais "
        'próxima de "hoje"',
    )


class ProposeAddGame(BaseModel):
    igdb_id: int = Field(description="Id vindo de search_catalog")
    title: str = Field(description="Título desse mesmo id, como veio em search_catalog")
    platform: str = Field(
        min_length=1,
        max_length=80,
        description="Plataforma que o usuário disse ter, como aparece no catálogo. Nunca chute",
    )
    status: GameStatus = Field(
        description="Use backlog se ele já tem e ainda não jogou. endless (sem fim) é para jogo "
        "online ou de jogar com amigos, que não se zera"
    )
    hours_played: float | None = Field(default=None, ge=0)
    rating: int | None = Field(
        default=None,
        ge=1,
        le=10,
        description="De 1 a 10. O app mostra em 5 estrelas: 4 estrelas = 8, 4,5 = 9",
    )
    notes: str | None = Field(default=None, description="Nunca ponha preço, loja nem data aqui")
    purchases: list[PurchaseArgs] = Field(
        default=[],
        description="Quanto ele pagou pelo jogo e pelas DLCs dele. Vazio se não disse o valor",
    )


class ProposeUpdateGame(BaseModel):
    game_id: uuid.UUID = Field(description="Id vindo de search_library")
    changes: GameUpdate = Field(
        description="Só os campos que mudam. hours_played é o total. rating vai de 1 a 10, o dobro "
        "das estrelas do app (4,5 estrelas = 9); null apaga a nota. O status endless é o sem fim: "
        "jogo online ou de jogar com amigos, que não se zera"
    )


class ProposePurchase(PurchaseArgs):
    game_id: uuid.UUID = Field(description="Id vindo de search_library")


@dataclass(frozen=True)
class Tool:
    description: str
    arguments: type[BaseModel]
    run: Callable[["Toolbox", Any], ToolResult]

    def spec(self, name: str) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": name,
                "description": self.description,
                "parameters": self.arguments.model_json_schema(),
            },
        }


class Toolbox:
    """Executa as ferramentas de uma resposta e acumula as propostas feitas nela.

    As propostas ficam fora da sessão do banco até o fim: elas só existem junto com a mensagem da
    IA, e a resposta ainda pode falhar.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.proposals: list[Proposal] = []

    def run(self, name: str, arguments: str) -> ToolResult:
        tool = TOOLS.get(name)
        if not tool:
            return {"error": f"Ferramenta desconhecida: {name}"}
        try:
            return tool.run(self, tool.arguments.model_validate_json(arguments or "{}"))
        except ValidationError as error:
            return {"error": "Argumentos inválidos", "details": _validation_details(error)}
        except ToolError as error:
            return {"error": str(error)}
        except catalog.CatalogUnavailable:
            return {"error": "O catálogo de jogos não respondeu. Avise o usuário."}

    def search_library(self, args: SearchLibrary) -> ToolResult:
        games = library.list_games(self.db, args.status, args.query)
        return {
            "total": len(games),
            "games": [describe_game(game) for game in games[:LIBRARY_LIMIT]],
        }

    def get_library_stats(self, _: NoArguments) -> ToolResult:
        return library.get_stats(self.db).model_dump(mode="json")

    def search_catalog(self, args: SearchCatalog) -> ToolResult:
        games = catalog.search(self.db, args.query)
        if not games:
            return {
                "games": [],
                "hint": "Nada encontrado. Tente só a parte mais conhecida do título, sem o nome da "
                "franquia ou do autor antes dele, ou o nome por extenso se for uma sigla.",
            }
        return {"games": [_describe_catalog(game) for game in games]}

    def propose_add_game(self, args: ProposeAddGame) -> ToolResult:
        game = catalog.get(self.db, args.igdb_id)
        if not game:
            raise ToolError("igdb_id não encontrado. Use search_catalog para achar o id certo.")
        # Com muitos jogos de uma vez, modelos pequenos trocam os ids entre eles.
        if memory.normalize(args.title) != memory.normalize(game.title):
            raise ToolError(
                f'O igdb_id {args.igdb_id} é de "{game.title}", não de "{args.title}". '
                "Nenhum cartão foi criado; use o id certo de search_catalog."
            )
        platform = _match_platform(args.platform, game)
        self._ensure_not_in_library(game.igdb_id, platform)
        data = AddGamePayload(
            **game.model_dump(exclude={"platforms"}),
            platform=platform,
            status=args.status,
            hours_played=args.hours_played or 0,
            rating=args.rating,
            notes=args.notes or "",
            purchases=[_purchase_details(item) for item in args.purchases],
        )
        return self._propose(ProposalKind.ADD_GAME, data)

    def propose_update_game(self, args: ProposeUpdateGame) -> ToolResult:
        try:
            game = library.get_game(self.db, args.game_id)
        except library.GameNotFound as error:
            raise ToolError("Jogo não encontrado. Use search_library para achar o id.") from error
        changes = {
            name: value
            for name, value in args.changes.model_dump(exclude_unset=True).items()
            if getattr(game, name) != value
        }
        if not changes:
            raise ToolError("Nada a mudar: o jogo já está assim.")
        data = UpdateGamePayload(
            game_id=game.id,
            title=game.title,
            cover_url=game.cover_url,
            changes=GameUpdate(**changes),
        )
        return self._propose(ProposalKind.UPDATE_GAME, data)

    def propose_purchase(self, args: ProposePurchase) -> ToolResult:
        try:
            game = library.get_game(self.db, args.game_id)
        except library.GameNotFound as error:
            raise ToolError(
                "Jogo não encontrado. Use search_library para achar o id. Se ele ainda não está na "
                "biblioteca, use propose_add_game com purchases."
            ) from error
        if args.kind == PurchaseKind.GAME and spending.find_price(self.db, game.id):
            raise ToolError(
                "Esse jogo já tem preço registrado. Para corrigir, o usuário edita nos detalhes "
                "do jogo."
            )
        data = PurchaseData(
            **_purchase_details(args).model_dump(),
            title=game.title,
            game_id=game.id,
            platform=game.platform,
        )
        return self._propose(ProposalKind.ADD_PURCHASE, data)

    def propose_memory(self, args: MemoryIn) -> ToolResult:
        data = MemoryIn(content=args.content.strip())
        if memory.find_duplicate(self.db, data.content):
            raise ToolError("Essa memória já existe.")
        return self._propose(ProposalKind.SAVE_MEMORY, data)

    def _ensure_not_in_library(self, igdb_id: int, platform: str) -> None:
        game = self.db.scalar(
            select(Game).where(Game.igdb_id == igdb_id, Game.platform == platform)
        )
        if game:
            raise ToolError(
                f"Esse jogo já está na biblioteca nessa plataforma (game_id {game.id}, "
                f"status {game.status}). Use propose_update_game se algo mudou ou "
                "propose_purchase para registrar quanto custou."
            )

    def _propose(self, kind: ProposalKind, data: BaseModel) -> ToolResult:
        payload = dump_payload(data)
        pending = self.db.scalars(
            select(Proposal).where(Proposal.kind == kind, Proposal.status == ProposalStatus.PENDING)
        )
        if any(
            _is_same(payload, other) for other in [*pending, *self.proposals] if other.kind == kind
        ):
            raise ToolError("Já existe um cartão pendente igual. Peça para o usuário confirmá-lo.")
        self.proposals.append(Proposal(kind=kind, payload=payload, status=ProposalStatus.PENDING))
        return {"result": "Cartão criado, aguardando o usuário confirmar. Nada foi salvo ainda."}


TOOLS: dict[str, Tool] = {
    "search_library": Tool(
        "Busca jogos na biblioteca do usuário por título e status.",
        SearchLibrary,
        Toolbox.search_library,
    ),
    "get_library_stats": Tool(
        "Totais da biblioteca: jogos por status, horas jogadas, horas de backlog e nota média.",
        NoArguments,
        Toolbox.get_library_stats,
    ),
    "search_catalog": Tool(
        "Busca jogos no catálogo geral, dentro ou fora da biblioteca.",
        SearchCatalog,
        Toolbox.search_catalog,
    ),
    "propose_add_game": Tool(
        "Cria um cartão para o usuário confirmar a adição de um jogo. Se ele não disse a "
        "plataforma e o jogo existe em mais de uma, pergunte antes em vez de "
        "chamar esta ferramenta.",
        ProposeAddGame,
        Toolbox.propose_add_game,
    ),
    "propose_update_game": Tool(
        "Cria um cartão para o usuário confirmar mudanças em um jogo da biblioteca.",
        ProposeUpdateGame,
        Toolbox.propose_update_game,
    ),
    "propose_purchase": Tool(
        "Cria um cartão para registrar quanto o usuário pagou por um jogo que já está na "
        "biblioteca, ou por uma DLC ou item dele.",
        ProposePurchase,
        Toolbox.propose_purchase,
    ),
    "propose_memory": Tool(
        "Cria um cartão para guardar um gosto, restrição ou contexto duradouro do usuário. "
        "Nunca use para fatos da biblioteca (status, horas, notas).",
        MemoryIn,
        Toolbox.propose_memory,
    ),
}

SPECS = [tool.spec(name) for name, tool in TOOLS.items()]


def describe_game(game: Game) -> dict[str, Any]:
    description = {
        "id": str(game.id),
        "title": game.title,
        "platform": game.platform,
        "status": game.status,
        "genres": game.genres,
        "hours_to_beat": None if game.status == GameStatus.ENDLESS else game.hours_to_beat,
        "hours_played": game.hours_played,
        "stars": game.rating and game.rating / 2,  # de 5, como o usuário vê
        "notes": game.notes[:TEXT_LIMIT],
    }
    if game.achievements:
        description["achievements"] = "{unlocked}/{total}".format(**game.achievements)
    return description


def _describe_catalog(game: CatalogGame) -> dict[str, Any]:
    return {
        **game.model_dump(include={"igdb_id", "title", "release_year", "platforms", "genres"}),
        "hours_to_beat": game.hours_to_beat,
        "summary": (game.summary or "")[:TEXT_LIMIT],
    }


def _match_platform(name: str, game: CatalogGame) -> str:
    if not game.platforms:
        return name.strip()
    wanted = name.strip().casefold()
    for platform in game.platforms:
        # A IGDB chama PC de "PC (Microsoft Windows)".
        if platform.casefold() == wanted or platform.casefold().startswith(f"{wanted} ("):
            return platform
    raise ToolError(
        f"Plataforma inválida para {game.title}. Opções: {', '.join(game.platforms)}. "
        "Se não der para saber qual é a do usuário, pergunte."
    )


def _purchase_details(args: PurchaseArgs) -> PurchaseDetails:
    if args.purchased_on and args.purchased_on > spending.today():
        raise ToolError(
            f"A data {args.purchased_on} está no futuro. Hoje é {spending.today()}; confira o ano."
        )
    return PurchaseDetails(
        amount_cents=round(args.amount * 100),
        kind=args.kind,
        store=args.store or None,
        purchased_on=args.purchased_on,
        note=args.item_name or "",
    )


def _is_same(payload: dict[str, Any], other: Proposal) -> bool:
    if other.kind == ProposalKind.SAVE_MEMORY:
        return memory.normalize(payload["content"]) == memory.normalize(other.payload["content"])
    return payload == other.payload


def _validation_details(error: ValidationError) -> list[str]:
    return [f"{'.'.join(map(str, item['loc']))}: {item['msg']}" for item in error.errors()]
