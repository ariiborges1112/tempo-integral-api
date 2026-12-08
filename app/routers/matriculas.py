from typing import Literal

from fastapi import APIRouter, Query, Response

from app.models.matricula import Etapa, MatriculaCreate, MatriculaUpdate
from app.services import matricula_service

router = APIRouter(prefix="/matriculas", tags=["Matrículas"])


@router.post("", status_code=201, summary="Registrar matrículas (escola + ano + etapa)")
def criar_matricula(dados: MatriculaCreate):
    return matricula_service.criar_matricula(dados)


@router.get("", summary="Listar matrículas (filtros simples + paginação)")
def listar_matriculas(
    escola_codigo_inep: str | None = Query(None, pattern=r"^\d{8}$"),
    ano: int | None = Query(None, ge=2007),
    etapa: Etapa | None = None,
    uf: str | None = Query(None, min_length=2, max_length=2),
    ordenar_por: str | None = Query(None, description="ano, etapa, uf, municipio, total_matriculas, matriculas_tempo_integral, percentual_tempo_integral"),
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
):
    return matricula_service.listar_matriculas(escola_codigo_inep, ano, etapa, uf, ordenar_por, ordem, pagina, tamanho)


@router.delete("", summary="Remover em massa as matrículas de um ano (delete_many)")
def deletar_por_ano(ano: int = Query(..., ge=2007), uf: str | None = Query(None, min_length=2, max_length=2)):
    return matricula_service.deletar_matriculas_por_ano(ano, uf)


@router.get("/{matricula_id}", summary="Buscar matrícula pelo id")
def buscar_matricula(matricula_id: str):
    return matricula_service.buscar_matricula(matricula_id)


@router.patch("/{matricula_id}", summary="Atualizar totais (recalcula o percentual)")
def atualizar_matricula(matricula_id: str, dados: MatriculaUpdate):
    return matricula_service.atualizar_matricula(matricula_id, dados)


@router.delete("/{matricula_id}", status_code=204, summary="Remover matrícula")
def deletar_matricula(matricula_id: str):
    matricula_service.deletar_matricula(matricula_id)
    return Response(status_code=204)
