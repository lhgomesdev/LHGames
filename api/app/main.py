from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.achievements.router import router as achievements_router
from app.agent import llm
from app.agent.router import router as agent_router
from app.auth import require_owner
from app.catalog.router import router as catalog_router
from app.config import get_settings
from app.library.router import router as library_router
from app.memory.router import router as memory_router
from app.spending.router import router as spending_router
from app.steam.router import router as steam_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    llm.warm_up()
    yield


app = FastAPI(title="LHGames API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    library_router,
    achievements_router,
    catalog_router,
    memory_router,
    agent_router,
    steam_router,
    spending_router,
):
    app.include_router(router, prefix="/api", dependencies=[Depends(require_owner)])


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "ai": settings.ai_enabled,
        "catalog": "igdb" if settings.igdb_enabled else "sample",
        "steam": settings.steam_enabled,
    }
