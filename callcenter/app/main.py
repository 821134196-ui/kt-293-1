from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.db.database import init_db
from app.routers import ivr, agent, acd, call, outbound, monitor


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(ivr.router, prefix="/api/v1")
app.include_router(agent.router, prefix="/api/v1")
app.include_router(acd.router, prefix="/api/v1")
app.include_router(call.router, prefix="/api/v1")
app.include_router(outbound.router, prefix="/api/v1")
app.include_router(monitor.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.APP_NAME}
