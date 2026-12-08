"""Operações sobre a coleção `matriculas` (matrículas por escola, ano e etapa)."""
import logging

from fastapi import HTTPException

from app.database import escolas, matriculas
from app.models.matricula import MatriculaCreate, MatriculaUpdate
from app.utils.consulta import intervalo, montar_ordenacao, paginar, regex_contem
from app.utils.object_id import serializar, validar_object_id

logger = logging.getLogger(__name__)

CAMPOS_ORDENACAO = {
    "ano", "etapa", "uf", "municipio",
    "total_matriculas", "matriculas_tempo_integral", "percentual_tempo_integral",
}


def calcular_percentual(integral: int, total: int) -> float:
    return round(integral / total * 100, 2) if total else 0.0


def criar_matricula(dados: MatriculaCreate) -> dict:
    escola = escolas.find_one({"codigo_inep": dados.escola_codigo_inep})
    if escola is None:
        raise HTTPException(status_code=404, detail=f"Escola {dados.escola_codigo_inep} não encontrada.")

    chave = {"escola_codigo_inep": dados.escola_codigo_inep, "ano": dados.ano, "etapa": dados.etapa}
    if matriculas.find_one(chave, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Já existe registro para essa escola, ano e etapa.")

    documento = dados.model_dump()
    documento["percentual_tempo_integral"] = calcular_percentual(
        dados.matriculas_tempo_integral, dados.total_matriculas
    )
    # Cópia de dados da escola (denormalização): evita $lookup nas análises mais comuns.
    for campo in ("uf", "codigo_municipio", "municipio", "dependencia_administrativa"):
        documento[campo] = escola[campo]

    matriculas.insert_one(documento)
    logger.info("Matrícula criada: escola=%s ano=%s etapa=%s", dados.escola_codigo_inep, dados.ano, dados.etapa)
    return serializar(documento)


def listar_matriculas(escola_codigo_inep, ano, etapa, uf, ordenar_por, ordem, pagina, tamanho) -> dict:
    filtro: dict = {}
    if escola_codigo_inep:
        filtro["escola_codigo_inep"] = escola_codigo_inep
    if ano:
        filtro["ano"] = ano
    if etapa:
        filtro["etapa"] = etapa
    if uf:
        filtro["uf"] = uf.upper()

    ordenacao = montar_ordenacao(ordenar_por, ordem, CAMPOS_ORDENACAO, "ano")
    return paginar(matriculas, filtro, ordenacao, pagina, tamanho)


def buscar_matriculas_avancado(
    anos, ano_min, ano_max, etapas, ufs, municipio, excluir_dependencia,
    percentual_min, percentual_menor_que, integral_maior_que, modo,
    ordenar_por, ordem, pagina, tamanho,
) -> dict:
    """Filtro dinâmico: cada parâmetro informado vira uma condição dentro de um $and."""
    condicoes: list[dict] = []

    if anos:
        condicoes.append({"ano": {"$in": anos}})
    faixa_anos = intervalo(ano_min, ano_max)  # $gte / $lte
    if faixa_anos:
        condicoes.append({"ano": faixa_anos})
    if etapas:
        condicoes.append({"etapa": {"$in": etapas}})
    if ufs:
        condicoes.append({"uf": {"$in": [u.upper() for u in ufs]}})
    if municipio:
        condicoes.append({"municipio": regex_contem(municipio)})
    if excluir_dependencia:
        condicoes.append({"dependencia_administrativa": {"$ne": excluir_dependencia}})
    if percentual_menor_que is not None:
        condicoes.append({"percentual_tempo_integral": {"$lt": percentual_menor_que}})

    # Duas condições que podem ser combinadas com E ($and) ou OU ($or).
    grupo = []
    if percentual_min is not None:
        grupo.append({"percentual_tempo_integral": {"$gte": percentual_min}})
    if integral_maior_que is not None:
        grupo.append({"matriculas_tempo_integral": {"$gt": integral_maior_que}})
    if grupo:
        condicoes.append({"$or": grupo} if modo == "ou" else {"$and": grupo})

    filtro = {"$and": condicoes} if condicoes else {}
    ordenacao = montar_ordenacao(ordenar_por, ordem, CAMPOS_ORDENACAO, "percentual_tempo_integral")
    return paginar(matriculas, filtro, ordenacao, pagina, tamanho)


def buscar_matricula(matricula_id: str) -> dict:
    doc = matriculas.find_one({"_id": validar_object_id(matricula_id)})
    if doc is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    return serializar(doc)


def atualizar_matricula(matricula_id: str, dados: MatriculaUpdate) -> dict:
    oid = validar_object_id(matricula_id)
    atual = matriculas.find_one({"_id": oid})
    if atual is None:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")

    alteracoes = dados.model_dump(exclude_unset=True, exclude_none=True)
    if not alteracoes:
        raise HTTPException(status_code=400, detail="Informe ao menos um campo para atualizar.")

    # A regra "integral <= total" precisa considerar o valor novo OU o que já estava salvo.
    total = alteracoes.get("total_matriculas", atual["total_matriculas"])
    integral = alteracoes.get("matriculas_tempo_integral", atual["matriculas_tempo_integral"])
    if integral > total:
        raise HTTPException(status_code=422, detail="matriculas_tempo_integral não pode ser maior que total_matriculas.")

    alteracoes["percentual_tempo_integral"] = calcular_percentual(integral, total)
    matriculas.update_one({"_id": oid}, {"$set": alteracoes})
    logger.info("Matrícula %s atualizada", matricula_id)
    return buscar_matricula(matricula_id)


def deletar_matricula(matricula_id: str) -> None:
    resultado = matriculas.delete_one({"_id": validar_object_id(matricula_id)})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Matrícula não encontrada.")
    logger.info("Matrícula %s removida", matricula_id)


def deletar_matriculas_por_ano(ano: int, uf: str | None) -> dict:
    """Útil para refazer uma importação que veio errada."""
    filtro: dict = {"ano": ano}
    if uf:
        filtro["uf"] = uf.upper()
    resultado = matriculas.delete_many(filtro)
    logger.warning("Removidas %d matrículas (filtro=%s)", resultado.deleted_count, filtro)
    return {"removidos": resultado.deleted_count}
