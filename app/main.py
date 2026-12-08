import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.logging_config import configurar_logging

configurar_logging()  # antes de importar o resto, para já registrar tudo

from app.database import client  # noqa: E402
from app.routers import acompanhamentos, analises, consultas, escolas, matriculas, programas  # noqa: E402
from app.utils.erros import (  # noqa: E402
    tratar_chave_duplicada,
    tratar_erro_inesperado,
    tratar_erro_mongo,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        client.admin.command("ping")
        logger.info("Conectado ao MongoDB")
    except PyMongoError as erro:
        logger.error("Não foi possível conectar ao MongoDB: %s", erro)
    yield
    client.close()


app = FastAPI(
    title="API – Educação em Tempo Integral (INEP)",
    description="Consulta e análise de matrículas em tempo integral, com dados abertos do Censo Escolar.",
    version="1.0.0",
    lifespan=lifespan,
)

# O Starlette escolhe o handler mais específico: DuplicateKeyError antes de PyMongoError.
app.add_exception_handler(DuplicateKeyError, tratar_chave_duplicada)
app.add_exception_handler(PyMongoError, tratar_erro_mongo)
app.add_exception_handler(Exception, tratar_erro_inesperado)


@app.middleware("http")
async def registrar_requisicoes(request: Request, call_next):
    inicio = time.perf_counter()
    resposta = await call_next(request)
    duracao_ms = (time.perf_counter() - inicio) * 1000
    logger.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, resposta.status_code, duracao_ms)
    return resposta


for modulo in (escolas, matriculas, programas, acompanhamentos, consultas, analises):
    app.include_router(modulo.router)


@app.get("/", tags=["Geral"])
def raiz():
    return {"mensagem": "API de Educação em Tempo Integral. Documentação interativa em /docs"}
