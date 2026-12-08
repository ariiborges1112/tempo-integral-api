"""Helpers de consulta: regex segura, ordenação validada e paginação."""
import math
import re

from fastapi import HTTPException
from pymongo import ASCENDING, DESCENDING

from app.utils.object_id import serializar


def regex_contem(texto: str) -> dict:
    """Busca 'contém', sem diferenciar maiúsculas. re.escape evita que o usuário
    injete uma regex própria (ex.: '.*' ou padrões que travam o servidor)."""
    return {"$regex": re.escape(texto), "$options": "i"}


def montar_ordenacao(ordenar_por: str | None, ordem: str, permitidos: set[str], padrao: str):
    campo = ordenar_por or padrao
    if campo not in permitidos:
        raise HTTPException(
            status_code=400,
            detail=f"Campo de ordenação inválido: '{campo}'. Use um de: {', '.join(sorted(permitidos))}.",
        )
    direcao = ASCENDING if ordem == "asc" else DESCENDING
    # "_id" como desempate: sem ele, registros com valor igual podem trocar de
    # posição entre uma página e outra.
    return [(campo, direcao), ("_id", ASCENDING)]


def paginar(colecao, filtro: dict, ordenacao: list, pagina: int, tamanho: int) -> dict:
    total = colecao.count_documents(filtro)
    cursor = (
        colecao.find(filtro)
        .sort(ordenacao)
        .skip((pagina - 1) * tamanho)
        .limit(tamanho)
    )
    return {
        "total": total,
        "pagina": pagina,
        "tamanho": tamanho,
        "total_paginas": math.ceil(total / tamanho) if total else 0,
        "itens": [serializar(doc) for doc in cursor],
    }


def intervalo(minimo, maximo) -> dict | None:
    """Monta {"$gte": minimo, "$lte": maximo} só com os limites informados."""
    condicao = {}
    if minimo is not None:
        condicao["$gte"] = minimo
    if maximo is not None:
        condicao["$lte"] = maximo
    return condicao or None
