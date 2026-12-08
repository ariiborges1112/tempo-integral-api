from typing import Literal

from fastapi import APIRouter, Query, Response

from app.models.programa import Esfera, ProgramaCreate, ProgramaUpdate
from app.services import programa_service

router = APIRouter(prefix="/programas", tags=["Programas"])


@router.post("", status_code=201, summary="Cadastrar programa")
def criar_programa(dados: ProgramaCreate):
    return programa_service.criar_programa(dados)


@router.post("/lote", status_code=201, summary="Cadastrar vários programas de uma vez (insert_many)")
def criar_programas_em_lote(lista: list[ProgramaCreate]):
    return programa_service.criar_programas_em_lote(lista)


@router.get("", summary="Listar programas")
def listar_programas(
    esfera: Esfera | None = None,
    ativo: bool | None = None,
    nome: str | None = Query(None, description="Contém (sem diferenciar maiúsculas)"),
    vigente_em: int | None = Query(None, ge=2000, le=2100, description="Programas vigentes naquele ano"),
    ordenar_por: str | None = Query(None, description="nome, esfera, ano_inicio, ano_fim, ativo"),
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
):
    return programa_service.listar_programas(esfera, ativo, nome, vigente_em, ordenar_por, ordem, pagina, tamanho)


@router.get("/{programa_id}", summary="Buscar programa pelo id")
def buscar_programa(programa_id: str):
    return programa_service.buscar_programa(programa_id)


@router.patch("/{programa_id}", summary="Atualizar programa (parcial)")
def atualizar_programa(programa_id: str, dados: ProgramaUpdate):
    return programa_service.atualizar_programa(programa_id, dados)


@router.delete("/{programa_id}", status_code=204, summary="Remover programa (e os vínculos com escolas)")
def deletar_programa(programa_id: str):
    programa_service.deletar_programa(programa_id)
    return Response(status_code=204)
