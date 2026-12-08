"""Operações sobre a coleção `programas` (programas de fomento ao tempo integral)."""
import logging

from fastapi import HTTPException

from app.database import escolas, programas
from app.models.programa import ProgramaCreate, ProgramaUpdate
from app.utils.consulta import montar_ordenacao, paginar, regex_contem
from app.utils.object_id import serializar, validar_object_id

logger = logging.getLogger(__name__)

CAMPOS_ORDENACAO = {"nome", "esfera", "ano_inicio", "ano_fim", "ativo"}


def criar_programa(dados: ProgramaCreate) -> dict:
    if programas.find_one({"nome": dados.nome, "esfera": dados.esfera}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Já existe um programa com esse nome nessa esfera.")
    documento = dados.model_dump()
    programas.insert_one(documento)
    logger.info("Programa criado: %s", dados.nome)
    return serializar(documento)


def criar_programas_em_lote(lista: list[ProgramaCreate]) -> dict:
    documentos = [item.model_dump() for item in lista]
    resultado = programas.insert_many(documentos)
    logger.info("%d programas inseridos em lote", len(resultado.inserted_ids))
    return {"inseridos": len(resultado.inserted_ids), "ids": [str(i) for i in resultado.inserted_ids]}


def listar_programas(esfera, ativo, nome, vigente_em, ordenar_por, ordem, pagina, tamanho) -> dict:
    condicoes: list[dict] = []
    if esfera:
        condicoes.append({"esfera": esfera})
    if ativo is not None:
        condicoes.append({"ativo": ativo})
    if nome:
        condicoes.append({"nome": regex_contem(nome)})
    if vigente_em:
        # Vigente = começou até esse ano E (não tem fim OU terminou nesse ano ou depois).
        # {"ano_fim": None} casa com campo nulo e também com campo ausente.
        condicoes.append({"ano_inicio": {"$lte": vigente_em}})
        condicoes.append({"$or": [{"ano_fim": None}, {"ano_fim": {"$gte": vigente_em}}]})

    filtro = {"$and": condicoes} if condicoes else {}
    ordenacao = montar_ordenacao(ordenar_por, ordem, CAMPOS_ORDENACAO, "nome")
    return paginar(programas, filtro, ordenacao, pagina, tamanho)


def buscar_programa(programa_id: str) -> dict:
    doc = programas.find_one({"_id": validar_object_id(programa_id)})
    if doc is None:
        raise HTTPException(status_code=404, detail="Programa não encontrado.")
    return serializar(doc)


def atualizar_programa(programa_id: str, dados: ProgramaUpdate) -> dict:
    oid = validar_object_id(programa_id)
    atual = programas.find_one({"_id": oid})
    if atual is None:
        raise HTTPException(status_code=404, detail="Programa não encontrado.")

    alteracoes = dados.model_dump(exclude_unset=True, exclude_none=True)
    if not alteracoes:
        raise HTTPException(status_code=400, detail="Informe ao menos um campo para atualizar.")

    inicio = alteracoes.get("ano_inicio", atual["ano_inicio"])
    fim = alteracoes.get("ano_fim", atual.get("ano_fim"))
    if fim is not None and fim < inicio:
        raise HTTPException(status_code=422, detail="ano_fim não pode ser anterior a ano_inicio.")

    programas.update_one({"_id": oid}, {"$set": alteracoes})
    logger.info("Programa %s atualizado", programa_id)
    return buscar_programa(programa_id)


def deletar_programa(programa_id: str) -> None:
    oid = validar_object_id(programa_id)
    resultado = programas.delete_one({"_id": oid})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Programa não encontrado.")

    # Remove o vínculo em todas as escolas que referenciavam esse programa.
    limpeza = escolas.update_many({"programa_ids": oid}, {"$pull": {"programa_ids": oid}})
    logger.info("Programa %s removido; vínculo retirado de %d escolas", programa_id, limpeza.modified_count)
