from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query, Response

from app.models.escola import (
    DependenciaAdministrativa,
    EscolaCreate,
    EscolaUpdate,
    Localizacao,
)
from app.models.infraestrutura import InfraestruturaCreate, InfraestruturaUpdate
from app.services import escola_service

router = APIRouter(prefix="/escolas", tags=["Escolas"])

# Valida o formato do código na própria URL (8 dígitos) antes de chegar ao service.
CodigoInep = Annotated[str, Path(pattern=r"^\d{8}$", description="Código INEP da escola (8 dígitos)")]


@router.post("", status_code=201, summary="Cadastrar escola")
def criar_escola(dados: EscolaCreate):
    return escola_service.criar_escola(dados)


@router.get("", summary="Listar escolas (filtros simples + paginação)")
def listar_escolas(
    uf: str | None = Query(None, min_length=2, max_length=2),
    municipio: str | None = Query(None, description="Contém (sem diferenciar maiúsculas)"),
    dependencia: DependenciaAdministrativa | None = None,
    localizacao: Localizacao | None = None,
    ordenar_por: str | None = Query(None, description="nome, uf, municipio, codigo_inep, dependencia_administrativa"),
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
):
    return escola_service.listar_escolas(uf, municipio, dependencia, localizacao, ordenar_por, ordem, pagina, tamanho)


@router.get("/{codigo_inep}", summary="Buscar escola pelo código INEP")
def buscar_escola(codigo_inep: CodigoInep):
    return escola_service.buscar_escola(codigo_inep)


@router.get("/{codigo_inep}/detalhes", summary="Escola com infraestrutura e programas ($lookup)")
def detalhar_escola(codigo_inep: CodigoInep):
    return escola_service.detalhar_escola(codigo_inep)


@router.patch("/{codigo_inep}", summary="Atualizar escola (parcial)")
def atualizar_escola(codigo_inep: CodigoInep, dados: EscolaUpdate):
    return escola_service.atualizar_escola(codigo_inep, dados)


@router.delete("/{codigo_inep}", summary="Remover escola e dados dependentes")
def deletar_escola(codigo_inep: CodigoInep):
    return escola_service.deletar_escola(codigo_inep)


# ---------------------------------------------------------------- N:N programas
@router.post("/{codigo_inep}/programas/{programa_id}", summary="Vincular programa à escola")
def vincular_programa(codigo_inep: CodigoInep, programa_id: str):
    return escola_service.vincular_programa(codigo_inep, programa_id)


@router.delete("/{codigo_inep}/programas/{programa_id}", summary="Desvincular programa da escola")
def desvincular_programa(codigo_inep: CodigoInep, programa_id: str):
    return escola_service.desvincular_programa(codigo_inep, programa_id)


# ---------------------------------------------------------------- 1:1 infraestrutura
@router.put("/{codigo_inep}/infraestrutura", summary="Criar ou substituir a infraestrutura da escola")
def salvar_infraestrutura(codigo_inep: CodigoInep, dados: InfraestruturaCreate):
    return escola_service.salvar_infraestrutura(codigo_inep, dados)


@router.get("/{codigo_inep}/infraestrutura", summary="Consultar a infraestrutura da escola")
def buscar_infraestrutura(codigo_inep: CodigoInep):
    return escola_service.buscar_infraestrutura(codigo_inep)


@router.patch("/{codigo_inep}/infraestrutura", summary="Atualizar infraestrutura (parcial)")
def atualizar_infraestrutura(codigo_inep: CodigoInep, dados: InfraestruturaUpdate):
    return escola_service.atualizar_infraestrutura(codigo_inep, dados)


@router.delete("/{codigo_inep}/infraestrutura", status_code=204, summary="Remover a infraestrutura da escola")
def deletar_infraestrutura(codigo_inep: CodigoInep):
    escola_service.deletar_infraestrutura(codigo_inep)
    return Response(status_code=204)
