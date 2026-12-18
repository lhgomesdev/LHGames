"""Lista de exemplo, usada quando não há credenciais da IGDB.

Os ids são negativos para nunca coincidirem com os da IGDB. Horas são aproximadas.
"""

import unicodedata

from app.catalog.schemas import CatalogGame

PC = "PC (Microsoft Windows)"
PS4 = "PlayStation 4"
PS5 = "PlayStation 5"
XBOX_ONE = "Xbox One"
XBOX_SERIES = "Xbox Series X|S"
SWITCH = "Nintendo Switch"


def _game(
    igdb_id: int,
    title: str,
    release_year: int,
    hours_to_beat: float,
    genres: list[str],
    platforms: list[str],
    summary: str,
) -> CatalogGame:
    return CatalogGame(
        igdb_id=igdb_id,
        title=title,
        release_year=release_year,
        hours_to_beat=hours_to_beat,
        genres=genres,
        platforms=platforms,
        summary=summary,
    )


GAMES = [
    _game(
        -1,
        "The Witcher 3: Wild Hunt",
        2015,
        103,
        ["RPG", "Aventura"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES, SWITCH],
        "Geralt de Rívia procura Ciri em um continente em guerra. "
        "Até as missões secundárias trazem escolhas com peso.",
    ),
    _game(
        -2,
        "Hades",
        2020,
        48,
        ["RPG", "Hack and slash", "Indie"],
        [PC, SWITCH, PS4, PS5, XBOX_ONE, XBOX_SERIES],
        "Zagreus tenta fugir do submundo, e cada morte faz a história avançar. "
        "Ação rápida em partidas curtas.",
    ),
    _game(
        -3,
        "Celeste",
        2018,
        14,
        ["Plataforma", "Indie"],
        [PC, SWITCH, PS4, XBOX_ONE],
        "Madeline escala uma montanha enquanto encara a própria ansiedade. "
        "Plataforma difícil, mas generosa com quem erra.",
    ),
    _game(
        -4,
        "Hollow Knight",
        2017,
        42,
        ["Plataforma", "Aventura", "Indie"],
        [PC, SWITCH, PS4, XBOX_ONE],
        "Um pequeno cavaleiro explora as ruínas de um reino de insetos, "
        "com mapa interligado e chefes exigentes.",
    ),
    _game(
        -5,
        "Elden Ring",
        2022,
        101,
        ["RPG", "Aventura"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES],
        "As Terras Intermédias formam um mundo aberto cheio de segredos e chefes difíceis. "
        "Quase nada é explicado, e descobrir faz parte da graça.",
    ),
    _game(
        -6,
        "Stardew Valley",
        2016,
        96,
        ["RPG", "Simulação", "Indie"],
        [PC, SWITCH, PS4, XBOX_ONE],
        "Você herda a fazenda do avô e recomeça a vida no interior, "
        "entre plantações, pescaria, minas e vizinhos.",
    ),
    _game(
        -7,
        "Portal 2",
        2011,
        10.5,
        ["Quebra-cabeça", "Plataforma"],
        [PC, "PlayStation 3", "Xbox 360", SWITCH],
        "Chell volta aos laboratórios da Aperture para resolver salas de teste com portais. "
        "Também tem uma campanha cooperativa.",
    ),
    _game(
        -8,
        "Disco Elysium",
        2019,
        30,
        ["RPG", "Aventura", "Indie"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES, SWITCH],
        "Um detetive sem memória investiga um assassinato e a si mesmo. "
        "Não há combate tradicional: tudo se resolve em diálogos.",
    ),
    _game(
        -9,
        "Outer Wilds",
        2019,
        22,
        ["Aventura", "Quebra-cabeça", "Indie"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES, SWITCH],
        "Um astronauta preso em um ciclo de 22 minutos explora um sistema solar em miniatura. "
        "O que avança é só o seu conhecimento.",
    ),
    _game(
        -10,
        "Red Dead Redemption 2",
        2018,
        84,
        ["Aventura", "Tiro"],
        [PC, PS4, XBOX_ONE],
        "Arthur Morgan vê sua gangue desmoronar no fim do Velho Oeste. "
        "Mundo aberto detalhado e de ritmo lento.",
    ),
    _game(
        -11,
        "God of War",
        2018,
        33,
        ["Aventura", "Hack and slash"],
        [PS4, PC],
        "Kratos e o filho Atreus atravessam os reinos nórdicos "
        "para cumprir o último desejo de uma mãe.",
    ),
    _game(
        -12,
        "The Legend of Zelda: Breath of the Wild",
        2017,
        98,
        ["Aventura"],
        [SWITCH, "Wii U"],
        "Link acorda após cem anos em uma Hyrule em ruínas. "
        "Dá para ir a qualquer lugar e resolver quase tudo do seu jeito.",
    ),
    _game(
        -13,
        "Super Mario Odyssey",
        2017,
        27,
        ["Plataforma", "Aventura"],
        [SWITCH],
        "Mario viaja por reinos bem diferentes com Cappy, "
        "o chapéu que permite controlar inimigos e objetos.",
    ),
    _game(
        -14,
        "Persona 5 Royal",
        2019,
        125,
        ["RPG", "Estratégia em turnos"],
        [PS4, PS5, PC, SWITCH, XBOX_ONE, XBOX_SERIES],
        "De dia, a rotina de um estudante em Tóquio; depois da aula, "
        "roubos de corações em palácios surreais.",
    ),
    _game(
        -15,
        "Baldur's Gate 3",
        2023,
        110,
        ["RPG", "Estratégia em turnos", "Aventura"],
        [PC, PS5, XBOX_SERIES],
        "Um grupo infectado por um parasita busca a cura nos Reinos Esquecidos. "
        "Combate em turnos e muita liberdade de escolha.",
    ),
    _game(
        -16,
        "Resident Evil 4",
        2023,
        20,
        ["Tiro", "Aventura"],
        [PC, PS4, PS5, XBOX_SERIES],
        "Leon procura a filha do presidente em um vilarejo tomado por um culto. "
        "Recriação moderna do clássico de 2005.",
    ),
    _game(
        -17,
        "Sekiro: Shadows Die Twice",
        2019,
        42,
        ["Aventura", "Hack and slash"],
        [PC, PS4, XBOX_ONE],
        "Um shinobi busca resgatar seu jovem mestre no Japão do período Sengoku. "
        "O combate gira em torno de aparar golpes no tempo certo.",
    ),
    _game(
        -18,
        "Slay the Spire",
        2019,
        50,
        ["Cartas e tabuleiro", "Estratégia", "Indie"],
        [PC, SWITCH, PS4, XBOX_ONE],
        "Monte um baralho enquanto sobe uma torre que muda a cada tentativa. "
        "Fácil de entender e difícil de largar.",
    ),
    _game(
        -19,
        "Undertale",
        2015,
        10,
        ["RPG", "Indie"],
        [PC, PS4, SWITCH, XBOX_ONE],
        "Uma criança cai em um mundo de monstros onde ninguém precisa morrer. "
        "O jogo se lembra das suas decisões.",
    ),
    _game(
        -20,
        "Inside",
        2016,
        4,
        ["Plataforma", "Quebra-cabeça", "Indie"],
        [PC, PS4, XBOX_ONE, SWITCH],
        "Um garoto foge por um cenário sombrio e sem uma palavra de explicação. "
        "Dá para terminar em uma noite.",
    ),
    _game(
        -21,
        "Journey",
        2012,
        2.5,
        ["Aventura", "Indie"],
        ["PlayStation 3", PS4, PC],
        "Uma travessia silenciosa pelo deserto rumo a uma montanha, "
        "às vezes ao lado de um desconhecido.",
    ),
    _game(
        -22,
        "What Remains of Edith Finch",
        2017,
        2.5,
        ["Aventura", "Indie"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES, SWITCH],
        "Edith volta à casa da família e revive, uma a uma, "
        "as histórias dos parentes que se foram.",
    ),
    _game(
        -23,
        "Cyberpunk 2077",
        2020,
        63,
        ["RPG", "Tiro", "Aventura"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES],
        "V tenta sobreviver em Night City com a mente de um roqueiro morto na cabeça. "
        "RPG em primeira pessoa com foco em história.",
    ),
    _game(
        -24,
        "DOOM Eternal",
        2020,
        19,
        ["Tiro"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES, SWITCH],
        "O Slayer enfrenta a invasão demoníaca da Terra em arenas frenéticas. "
        "Parar de se mexer é morrer.",
    ),
    _game(
        -25,
        "Forza Horizon 5",
        2021,
        40,
        ["Corrida", "Esporte"],
        [PC, XBOX_ONE, XBOX_SERIES, PS5],
        "Festival de corridas em uma versão aberta do México, "
        "com centenas de carros e clima descontraído.",
    ),
    _game(
        -26,
        "It Takes Two",
        2021,
        14,
        ["Plataforma", "Aventura"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES, SWITCH],
        "Um casal em crise vira boneco e precisa cooperar para voltar ao normal. "
        "Só funciona em dupla.",
    ),
    _game(
        -27,
        "Sid Meier's Civilization VI",
        2016,
        65,
        ["Estratégia em turnos", "Estratégia", "Simulação"],
        [PC, SWITCH, PS4, XBOX_ONE],
        "Conduza uma civilização da Idade da Pedra à era espacial. "
        "A fama de “só mais um turno” é merecida.",
    ),
    _game(
        -28,
        "Street Fighter 6",
        2023,
        27,
        ["Luta"],
        [PC, PS4, PS5, XBOX_SERIES],
        "A série de luta da Capcom com controles modernos para iniciantes "
        "e uma campanha em mundo semiaberto.",
    ),
    _game(
        -29,
        "Assassin's Creed Valhalla",
        2020,
        100,
        ["RPG", "Aventura"],
        [PC, PS4, PS5, XBOX_ONE, XBOX_SERIES],
        "Eivor lidera um clã viking na conquista da Inglaterra medieval. "
        "Mapa enorme e muitas atividades.",
    ),
    _game(
        -30,
        "Return of the Obra Dinn",
        2018,
        9,
        ["Quebra-cabeça", "Aventura", "Indie"],
        [PC, PS4, XBOX_ONE, SWITCH],
        "Um navio volta vazio, e cabe a você deduzir o destino dos 60 a bordo. "
        "Pura investigação, sem marcadores.",
    ),
]


def search(query: str, limit: int) -> list[CatalogGame]:
    words = _normalize(query).split()
    matches = [game for game in GAMES if all(word in _normalize(game.title) for word in words)]
    return matches[:limit]


def get(igdb_id: int) -> CatalogGame | None:
    return next((game for game in GAMES if game.igdb_id == igdb_id), None)


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if char.isalnum() or char.isspace())
