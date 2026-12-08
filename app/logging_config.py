"""Configuração de logs: console + arquivo com rotação (logs/app.log)."""
import logging
import os
from logging.handlers import RotatingFileHandler

from app.config import LOG_LEVEL

_configurado = False


def configurar_logging() -> None:
    global _configurado
    if _configurado:  # evita handlers duplicados se a função for chamada duas vezes
        return

    os.makedirs("logs", exist_ok=True)
    formato = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )

    console = logging.StreamHandler()
    arquivo = RotatingFileHandler(
        "logs/app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )

    raiz = logging.getLogger()
    raiz.setLevel(LOG_LEVEL)
    for handler in (console, arquivo):
        handler.setFormatter(formato)
        raiz.addHandler(handler)

    # O driver do Mongo é muito "falante" em DEBUG; deixamos só avisos e erros.
    logging.getLogger("pymongo").setLevel(logging.WARNING)
    _configurado = True
