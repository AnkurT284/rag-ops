from fastapi import APIRouter, HTTPException
from app.db.session import get_db
from redis import asyncio as aioredis
import httpx

router = APIRouter()


@router.get("/")
async def health_check():
    status = {
        "postgres": "unknown",
        "redis": "unknown",
        "chromadb": "unknown",
    }

    # Check PostgreSQL
    try:
        async for _ in get_db():
            status["postgres"] = "ok"
            break
    except Exception:
        status["postgres"] = "error"

    # Check Redis
    try:
        redis = aioredis.from_url("redis://redis:6379")
        await redis.ping()
        await redis.close()
        status["redis"] = "ok"
    except Exception:
        status["redis"] = "error"

    # Check ChromaDB
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get("http://chroma-db:8000/api/v1/heartbeat", timeout=5.0)
            if resp.status_code == 200:
                status["chromadb"] = "ok"
            else:
                status["chromadb"] = "error"
    except Exception:
        status["chromadb"] = "error"

    all_ok = all(v == "ok" for v in status.values())
    if not all_ok:
        raise HTTPException(status_code=503, detail=status)

    return status
