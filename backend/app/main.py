"""Cria a aplicação FastAPI, registra suas rotas e oferece o endpoint de saúde."""

import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI, HTTPException
from starlette.concurrency import run_in_threadpool
from app.core.config import get_database_url
from app.core.database import open_pool, close_pool
from app.services.mail_delivery import deliver_mail_batch
from app.api.v2 import router as v2_router
from app.v2.events import router as v2_events_router

from app.api.auth import router as auth_router
from app.api.precheckins import router as precheckins_router
from app.api.queues import router as queues_router
from app.api.tickets import router as tickets_router
from app.api.websocket import router as websocket_router

async def mail_loop():
    while True:
        try:
            await run_in_threadpool(deliver_mail_batch)
        except HTTPException:
            pass
        await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(app):
    if url := get_database_url():
        open_pool(url)
    task=asyncio.create_task(mail_loop())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        close_pool()


app = FastAPI(title="FilaFlow API",lifespan=lifespan)
app.include_router(v2_router)
app.include_router(v2_events_router)

# Inclui as rotas de filas para que o servidor possa receber suas requisições.
app.include_router(precheckins_router)
app.include_router(queues_router)
app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(websocket_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    # Verifica apenas se a API responde; não acessa banco ou serviços externos.
    return {"status": "ok"}
