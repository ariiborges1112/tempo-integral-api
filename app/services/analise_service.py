"""Consultas estatísticas com pipelines de agregação (aggregate)."""
from typing import Literal

from fastapi import HTTPException

from app.database import matriculas
from app.models.infraestrutura import RECURSOS_INFRAESTRUTURA


def _percentual(integral: str, total: str) -> dict:
    """Expressão: integral / total * 100, arredondado, tratando divisão por zero."""
    return {
        "$cond": [
            {"$gt": [total, 0]},
            {"$round": [{"$multiply": [{"$divide": [integral, total]}, 100]}, 2]},
            0,
        ]
    }


def _filtro_base(**campos) -> dict:
    """Monta um $match só com os campos que não são None."""
    return {chave: valor for chave, valor in campos.items() if valor is not None}


def estatisticas_gerais(ano: int | None) -> dict:
    """Contagem, soma, média, mínimo e máximo em uma única passada ($group com _id nulo)."""
    pipeline = [
        {"$match": _filtro_base(ano=ano)},
        {
            "$group": {
                "_id": None,
                "total_registros": {"$sum": 1},
                "escolas": {"$addToSet": "$escola_codigo_inep"},
                "soma_matriculas": {"$sum": "$total_matriculas"},
                "soma_tempo_integral": {"$sum": "$matriculas_tempo_integral"},
                "media_percentual": {"$avg": "$percentual_tempo_integral"},
                "menor_percentual": {"$min": "$percentual_tempo_integral"},
                "maior_percentual": {"$max": "$percentual_tempo_integral"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "total_registros": 1,
                "qtd_escolas": {"$size": "$escolas"},
                "soma_matriculas": 1,
                "soma_tempo_integral": 1,
                "media_percentual": {"$round": ["$media_percentual", 2]},
                "menor_percentual": 1,
                "maior_percentual": 1,
                "percentual_geral": _percentual("$soma_tempo_integral", "$soma_matriculas"),
            }
        },
    ]
    resultado = list(matriculas.aggregate(pipeline))
    return resultado[0] if resultado else {}


def evolucao_tempo_integral(uf, codigo_municipio, etapa) -> list[dict]:
    """Série temporal: % de matrículas em tempo integral por ano."""
    pipeline = [
        {"$match": _filtro_base(uf=uf.upper() if uf else None, codigo_municipio=codigo_municipio, etapa=etapa)},
        {
            "$group": {
                "_id": "$ano",
                "total_matriculas": {"$sum": "$total_matriculas"},
                "tempo_integral": {"$sum": "$matriculas_tempo_integral"},
                "escolas": {"$addToSet": "$escola_codigo_inep"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "ano": "$_id",
                "total_matriculas": 1,
                "tempo_integral": 1,
                "qtd_escolas": {"$size": "$escolas"},
                "percentual_tempo_integral": _percentual("$tempo_integral", "$total_matriculas"),
            }
        },
        {"$sort": {"ano": 1}},
    ]
    return list(matriculas.aggregate(pipeline))


def ranking_municipios(ano: int, etapa, uf, minimo_matriculas: int, limite: int) -> list[dict]:
    """Municípios com maior % de tempo integral. minimo_matriculas evita que
    municípios minúsculos (ex.: 10 alunos) dominem o ranking."""
    pipeline = [
        {"$match": _filtro_base(ano=ano, etapa=etapa, uf=uf.upper() if uf else None)},
        {
            "$group": {
                "_id": {"codigo_municipio": "$codigo_municipio", "municipio": "$municipio", "uf": "$uf"},
                "total_matriculas": {"$sum": "$total_matriculas"},
                "tempo_integral": {"$sum": "$matriculas_tempo_integral"},
            }
        },
        {"$match": {"total_matriculas": {"$gte": minimo_matriculas}}},
        {
            "$project": {
                "_id": 0,
                "codigo_municipio": "$_id.codigo_municipio",
                "municipio": "$_id.municipio",
                "uf": "$_id.uf",
                "total_matriculas": 1,
                "tempo_integral": 1,
                "percentual_tempo_integral": _percentual("$tempo_integral", "$total_matriculas"),
            }
        },
        {"$sort": {"percentual_tempo_integral": -1, "municipio": 1}},
        {"$limit": limite},
    ]
    return list(matriculas.aggregate(pipeline))


def variacao_municipios(ano_inicial: int, ano_final: int, uf, sentido: Literal["crescimento", "queda"], limite: int):
    """Quais municípios mais cresceram (ou mais caíram) em pontos percentuais entre dois anos.
    O truque: $sum + $cond cria "colunas" por ano dentro de um único $group."""
    if ano_inicial >= ano_final:
        raise HTTPException(status_code=400, detail="ano_inicial deve ser menor que ano_final.")

    def soma_do_ano(ano: int, campo: str) -> dict:
        return {"$sum": {"$cond": [{"$eq": ["$ano", ano]}, campo, 0]}}

    pipeline = [
        {"$match": {"ano": {"$in": [ano_inicial, ano_final]}, **_filtro_base(uf=uf.upper() if uf else None)}},
        {
            "$group": {
                "_id": {"codigo_municipio": "$codigo_municipio", "municipio": "$municipio", "uf": "$uf"},
                "total_inicial": soma_do_ano(ano_inicial, "$total_matriculas"),
                "integral_inicial": soma_do_ano(ano_inicial, "$matriculas_tempo_integral"),
                "total_final": soma_do_ano(ano_final, "$total_matriculas"),
                "integral_final": soma_do_ano(ano_final, "$matriculas_tempo_integral"),
            }
        },
        {"$match": {"total_inicial": {"$gt": 0}, "total_final": {"$gt": 0}}},  # existe nos dois anos
        {
            "$project": {
                "_id": 0,
                "codigo_municipio": "$_id.codigo_municipio",
                "municipio": "$_id.municipio",
                "uf": "$_id.uf",
                "percentual_inicial": _percentual("$integral_inicial", "$total_inicial"),
                "percentual_final": _percentual("$integral_final", "$total_final"),
            }
        },
        {
            "$addFields": {
                "variacao_pontos_percentuais": {
                    "$round": [{"$subtract": ["$percentual_final", "$percentual_inicial"]}, 2]
                }
            }
        },
        {"$sort": {"variacao_pontos_percentuais": -1 if sentido == "crescimento" else 1}},
        {"$limit": limite},
    ]
    return list(matriculas.aggregate(pipeline))


def comparacao_por_infraestrutura(ano: int, recurso: str) -> list[dict]:
    """$lookup matriculas -> infraestrutura: o % de tempo integral é diferente em escolas
    COM e SEM determinado recurso (biblioteca, internet, refeitório...)?"""
    if recurso not in RECURSOS_INFRAESTRUTURA:
        raise HTTPException(
            status_code=400,
            detail=f"Recurso inválido. Use um de: {', '.join(RECURSOS_INFRAESTRUTURA)}.",
        )
    pipeline = [
        {"$match": {"ano": ano}},
        {
            "$lookup": {
                "from": "infraestrutura",
                "localField": "escola_codigo_inep",
                "foreignField": "escola_codigo_inep",
                "as": "infra",
            }
        },
        {"$unwind": "$infra"},  # descarta matrículas de escolas sem infraestrutura cadastrada
        {
            "$group": {
                "_id": f"$infra.{recurso}",
                "qtd_registros": {"$sum": 1},
                "total_matriculas": {"$sum": "$total_matriculas"},
                "tempo_integral": {"$sum": "$matriculas_tempo_integral"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "recurso": {"$literal": recurso},
                "possui_recurso": "$_id",
                "qtd_registros": 1,
                "total_matriculas": 1,
                "tempo_integral": 1,
                "percentual_tempo_integral": _percentual("$tempo_integral", "$total_matriculas"),
            }
        },
        {"$sort": {"possui_recurso": -1}},
    ]
    return list(matriculas.aggregate(pipeline))


def comparacao_por_localizacao(ano: int) -> list[dict]:
    """$lookup matriculas -> escolas: compara escolas urbanas e rurais."""
    pipeline = [
        {"$match": {"ano": ano}},
        {
            "$lookup": {
                "from": "escolas",
                "localField": "escola_codigo_inep",
                "foreignField": "codigo_inep",
                "as": "escola",
            }
        },
        {"$unwind": "$escola"},
        {
            "$group": {
                "_id": "$escola.localizacao",
                "total_matriculas": {"$sum": "$total_matriculas"},
                "tempo_integral": {"$sum": "$matriculas_tempo_integral"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "localizacao": "$_id",
                "total_matriculas": 1,
                "tempo_integral": 1,
                "percentual_tempo_integral": _percentual("$tempo_integral", "$total_matriculas"),
            }
        },
        {"$sort": {"localizacao": 1}},
    ]
    return list(matriculas.aggregate(pipeline))
