"""Operações sobre `acompanhamentos`: registros criados pela própria equipe/usuários
da API (ações, visitas, metas) para escolas. É a coleção com CRUD "de verdade"."""
import logging
from datetime import date, datetime, time, timezone

from fastapi import HTTPException

from app.database import acompanhamentos, escolas
from app.models.acompanhamento import AcompanhamentoCreate, AcompanhamentoUpdate
from app.utils.consulta import montar_ordenacao, paginar
from app.utils.object_id import serializar, validar_object_id

logger = logging.getLogger(__name__)

CAMPOS_ORDENACAO = {"data_registro", "data_prevista", "status", "prioridade", "responsavel"}
CAMPOS_DATA = {"data_registro", "data_prevista", "data_atualizacao"}


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def criar_acompanhamento(dados: AcompanhamentoCreate) -> dict:
    if escolas.find_one({"codigo_inep": dados.escola_codigo_inep}, {"_id": 1}) is None:
        raise HTTPException(status_code=404, detail=f"Escola {dados.escola_codigo_inep} não encontrada.")

    agora = _agora()
    documento = dados.model_dump()
    documento["data_registro"] = agora
    documento["data_atualizacao"] = agora

    acompanhamentos.insert_one(documento)
    logger.info("Acompanhamento criado para a escola %s", dados.escola_codigo_inep)
    return serializar(documento)


def listar_acompanhamentos(
    escola_codigo_inep, status, prioridade, campo_data, data_inicio, data_fim,
    ordenar_por, ordem, pagina, tamanho,
) -> dict:
    filtro: dict = {}
    if escola_codigo_inep:
        filtro["escola_codigo_inep"] = escola_codigo_inep
    if status:
        filtro["status"] = {"$in": status}
    if prioridade:
        filtro["prioridade"] = prioridade

    # Intervalo de datas (requisito do trabalho): o dia final é incluído até 23:59:59.
    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(status_code=400, detail="data_inicio não pode ser posterior a data_fim.")
    if campo_data not in CAMPOS_DATA:
        raise HTTPException(status_code=400, detail=f"campo_data inválido. Use um de: {', '.join(sorted(CAMPOS_DATA))}.")

    faixa: dict = {}
    if data_inicio:
        faixa["$gte"] = datetime.combine(data_inicio, time.min, tzinfo=timezone.utc)
    if data_fim:
        faixa["$lte"] = datetime.combine(data_fim, time.max, tzinfo=timezone.utc)
    if faixa:
        filtro[campo_data] = faixa

    ordenacao = montar_ordenacao(ordenar_por, ordem, CAMPOS_ORDENACAO, "data_registro")
    return paginar(acompanhamentos, filtro, ordenacao, pagina, tamanho)


def buscar_acompanhamento(acompanhamento_id: str) -> dict:
    doc = acompanhamentos.find_one({"_id": validar_object_id(acompanhamento_id)})
    if doc is None:
        raise HTTPException(status_code=404, detail="Acompanhamento não encontrado.")
    return serializar(doc)


def atualizar_acompanhamento(acompanhamento_id: str, dados: AcompanhamentoUpdate) -> dict:
    oid = validar_object_id(acompanhamento_id)
    alteracoes = dados.model_dump(exclude_unset=True, exclude_none=True)
    if not alteracoes:
        raise HTTPException(status_code=400, detail="Informe ao menos um campo para atualizar.")

    alteracoes["data_atualizacao"] = _agora()
    resultado = acompanhamentos.update_one({"_id": oid}, {"$set": alteracoes})
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail="Acompanhamento não encontrado.")
    logger.info("Acompanhamento %s atualizado", acompanhamento_id)
    return buscar_acompanhamento(acompanhamento_id)


def deletar_acompanhamento(acompanhamento_id: str) -> None:
    resultado = acompanhamentos.delete_one({"_id": validar_object_id(acompanhamento_id)})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Acompanhamento não encontrado.")
    logger.info("Acompanhamento %s removido", acompanhamento_id)


def deletar_por_status(status: str, ate_data: date | None) -> dict:
    """Limpeza em massa (delete_many), por exemplo dos cancelados mais antigos que uma data."""
    filtro: dict = {"status": status}
    if ate_data:
        filtro["data_registro"] = {"$lte": datetime.combine(ate_data, time.max, tzinfo=timezone.utc)}
    resultado = acompanhamentos.delete_many(filtro)
    logger.warning("Removidos %d acompanhamentos (filtro=%s)", resultado.deleted_count, filtro)
    return {"removidos": resultado.deleted_count}
