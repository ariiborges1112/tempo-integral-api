"""Regras de negócio e operações no MongoDB para a coleção `escolas`
(e para a infraestrutura, que é um sub-recurso 1:1 da escola)."""
import logging

from bson import ObjectId
from fastapi import HTTPException

from app.database import (
    acompanhamentos,
    escolas,
    infraestrutura,
    matriculas,
    programas,
)
from app.models.escola import EscolaCreate, EscolaUpdate
from app.models.infraestrutura import InfraestruturaCreate, InfraestruturaUpdate
from app.utils.consulta import montar_ordenacao, paginar, regex_contem
from app.utils.object_id import serializar, validar_object_id

logger = logging.getLogger(__name__)

CAMPOS_ORDENACAO = {"nome", "uf", "municipio", "codigo_inep", "dependencia_administrativa"}
# Campos copiados (denormalizados) para a coleção matriculas.
CAMPOS_DENORMALIZADOS = ("uf", "codigo_municipio", "municipio", "dependencia_administrativa")


# ----------------------------------------------------------------- auxiliares
def _obter_escola_ou_404(codigo_inep: str) -> dict:
    escola = escolas.find_one({"codigo_inep": codigo_inep})
    if escola is None:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não encontrada.")
    return escola


def _ids_programas_validos(ids: list[str]) -> list[ObjectId]:
    object_ids = [validar_object_id(i) for i in ids]
    if object_ids:
        existentes = programas.count_documents({"_id": {"$in": object_ids}})
        if existentes != len(set(object_ids)):
            raise HTTPException(status_code=404, detail="Um ou mais programas informados não existem.")
    return list(dict.fromkeys(object_ids))  # remove repetidos mantendo a ordem


# ----------------------------------------------------------------------- CRUD
def criar_escola(dados: EscolaCreate) -> dict:
    if escolas.find_one({"codigo_inep": dados.codigo_inep}, {"_id": 1}):
        raise HTTPException(status_code=409, detail=f"Já existe escola com o código INEP {dados.codigo_inep}.")

    documento = dados.model_dump()
    documento["programa_ids"] = _ids_programas_validos(dados.programa_ids)

    escolas.insert_one(documento)  # o PyMongo adiciona "_id" ao próprio dicionário
    logger.info("Escola criada: %s", dados.codigo_inep)
    return serializar(documento)


def listar_escolas(uf, municipio, dependencia, localizacao, ordenar_por, ordem, pagina, tamanho) -> dict:
    filtro: dict = {}
    if uf:
        filtro["uf"] = uf.upper()
    if municipio:
        filtro["municipio"] = regex_contem(municipio)
    if dependencia:
        filtro["dependencia_administrativa"] = dependencia
    if localizacao:
        filtro["localizacao"] = localizacao

    ordenacao = montar_ordenacao(ordenar_por, ordem, CAMPOS_ORDENACAO, "nome")
    return paginar(escolas, filtro, ordenacao, pagina, tamanho)


def buscar_escolas_avancado(
    q, codigos_municipio, dependencias, excluir_dependencia, localizacao,
    apenas_com_programas, ordenar_por, ordem, pagina, tamanho,
) -> dict:
    """Combina vários operadores: $or (texto), $in, $ne, $and e $ne em array."""
    condicoes: list[dict] = []

    if q:  # texto livre: procura no nome OU no município
        condicoes.append({"$or": [{"nome": regex_contem(q)}, {"municipio": regex_contem(q)}]})
    if codigos_municipio:
        condicoes.append({"codigo_municipio": {"$in": codigos_municipio}})
    if dependencias:
        condicoes.append({"dependencia_administrativa": {"$in": dependencias}})
    if excluir_dependencia:
        condicoes.append({"dependencia_administrativa": {"$ne": excluir_dependencia}})
    if localizacao:
        condicoes.append({"localizacao": localizacao})
    if apenas_com_programas:
        condicoes.append({"programa_ids": {"$ne": []}})  # array não vazio

    filtro = {"$and": condicoes} if condicoes else {}
    ordenacao = montar_ordenacao(ordenar_por, ordem, CAMPOS_ORDENACAO, "nome")
    return paginar(escolas, filtro, ordenacao, pagina, tamanho)


def buscar_escola(codigo_inep: str) -> dict:
    return serializar(_obter_escola_ou_404(codigo_inep))


def detalhar_escola(codigo_inep: str) -> dict:
    """Escola + infraestrutura (1:1) + programas (N:N) em uma única consulta, com $lookup."""
    pipeline = [
        {"$match": {"codigo_inep": codigo_inep}},
        {  # N:N -> localField é um ARRAY de _id; o Mongo casa com qualquer elemento
            "$lookup": {
                "from": "programas",
                "localField": "programa_ids",
                "foreignField": "_id",
                "as": "programas",
            }
        },
        {  # 1:1 -> via código INEP
            "$lookup": {
                "from": "infraestrutura",
                "localField": "codigo_inep",
                "foreignField": "escola_codigo_inep",
                "as": "infraestrutura",
            }
        },
        {"$unwind": {"path": "$infraestrutura", "preserveNullAndEmptyArrays": True}},
        {"$project": {"programa_ids": 0}},
    ]
    resultado = list(escolas.aggregate(pipeline))
    if not resultado:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não encontrada.")
    return serializar(resultado[0])


def atualizar_escola(codigo_inep: str, dados: EscolaUpdate) -> dict:
    # exclude_unset: só o que o cliente enviou; exclude_none: ignora "null" explícito.
    alteracoes = dados.model_dump(exclude_unset=True, exclude_none=True)
    if not alteracoes:
        raise HTTPException(status_code=400, detail="Informe ao menos um campo para atualizar.")

    resultado = escolas.update_one({"codigo_inep": codigo_inep}, {"$set": alteracoes})
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não encontrada.")

    # Se mudou um dado copiado para as matrículas, propaga com update_many.
    copiados = {c: alteracoes[c] for c in CAMPOS_DENORMALIZADOS if c in alteracoes}
    if copiados:
        propagado = matriculas.update_many({"escola_codigo_inep": codigo_inep}, {"$set": copiados})
        logger.info("Escola %s: %d matrículas atualizadas em cascata", codigo_inep, propagado.modified_count)

    logger.info("Escola atualizada: %s (%s)", codigo_inep, ", ".join(alteracoes))
    return buscar_escola(codigo_inep)


def deletar_escola(codigo_inep: str) -> dict:
    resultado = escolas.delete_one({"codigo_inep": codigo_inep})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não encontrada.")

    # Exclusão em cascata: o MongoDB não tem chave estrangeira, então fazemos nós mesmos.
    filtro = {"escola_codigo_inep": codigo_inep}
    removidos = {
        "matriculas": matriculas.delete_many(filtro).deleted_count,
        "infraestrutura": infraestrutura.delete_many(filtro).deleted_count,
        "acompanhamentos": acompanhamentos.delete_many(filtro).deleted_count,
    }
    logger.info("Escola %s removida junto com %s", codigo_inep, removidos)
    return {"mensagem": f"Escola {codigo_inep} removida.", "removidos_em_cascata": removidos}


# ------------------------------------------------------- relação N:N (programas)
def vincular_programa(codigo_inep: str, programa_id: str) -> dict:
    oid = validar_object_id(programa_id)
    if programas.find_one({"_id": oid}, {"_id": 1}) is None:
        raise HTTPException(status_code=404, detail="Programa não encontrado.")

    # $addToSet: adiciona só se ainda não existir (não duplica o vínculo).
    resultado = escolas.update_one({"codigo_inep": codigo_inep}, {"$addToSet": {"programa_ids": oid}})
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não encontrada.")
    logger.info("Programa %s vinculado à escola %s", programa_id, codigo_inep)
    return buscar_escola(codigo_inep)


def desvincular_programa(codigo_inep: str, programa_id: str) -> dict:
    oid = validar_object_id(programa_id)
    resultado = escolas.update_one({"codigo_inep": codigo_inep}, {"$pull": {"programa_ids": oid}})
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não encontrada.")
    logger.info("Programa %s desvinculado da escola %s", programa_id, codigo_inep)
    return buscar_escola(codigo_inep)


# ----------------------------------------------- infraestrutura (relação 1:1)
def salvar_infraestrutura(codigo_inep: str, dados: InfraestruturaCreate) -> dict:
    """PUT: cria ou substitui por completo. Como é 1:1, "criar" e "substituir" se fundem."""
    _obter_escola_ou_404(codigo_inep)
    documento = {"escola_codigo_inep": codigo_inep, **dados.model_dump()}
    infraestrutura.replace_one({"escola_codigo_inep": codigo_inep}, documento, upsert=True)
    logger.info("Infraestrutura salva para a escola %s", codigo_inep)
    return buscar_infraestrutura(codigo_inep)


def buscar_infraestrutura(codigo_inep: str) -> dict:
    doc = infraestrutura.find_one({"escola_codigo_inep": codigo_inep})
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não tem infraestrutura cadastrada.")
    return serializar(doc)


def atualizar_infraestrutura(codigo_inep: str, dados: InfraestruturaUpdate) -> dict:
    alteracoes = dados.model_dump(exclude_unset=True, exclude_none=True)
    if not alteracoes:
        raise HTTPException(status_code=400, detail="Informe ao menos um campo para atualizar.")
    resultado = infraestrutura.update_one({"escola_codigo_inep": codigo_inep}, {"$set": alteracoes})
    if resultado.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não tem infraestrutura cadastrada.")
    return buscar_infraestrutura(codigo_inep)


def deletar_infraestrutura(codigo_inep: str) -> None:
    resultado = infraestrutura.delete_one({"escola_codigo_inep": codigo_inep})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Escola {codigo_inep} não tem infraestrutura cadastrada.")
    logger.info("Infraestrutura removida da escola %s", codigo_inep)
