from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config.logging import setup_logging
from app.api.health import router as health_router
from app.db.session import engine
from app.db.models import Base

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title="RAG-OPS API",
    description="RAG pipeline benchmarking platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health_router, prefix="/health", tags=["health"])
