"""Handlers globais: transformam falhas técnicas em respostas amigáveis."""
import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError, PyMongoError

logger = logging.getLogger(__name__)


async def tratar_chave_duplicada(request: Request, exc: DuplicateKeyError):
    logger.warning("Chave duplicada em %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=409,
        content={"detail": "Já existe um registro com esses dados (valor duplicado)."},
    )


async def tratar_erro_mongo(request: Request, exc: PyMongoError):
    logger.error("Erro no MongoDB em %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "Não foi possível acessar o banco de dados. Tente novamente em instantes."},
    )


async def tratar_erro_inesperado(request: Request, exc: Exception):
    logger.exception("Erro inesperado em %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Ocorreu um erro interno. A equipe já pode consultar o log."},
    )
