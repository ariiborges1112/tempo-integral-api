"""Consultas avançadas: filtros dinâmicos com operadores do MongoDB, ordenação e paginação."""
from typing import Literal

from fastapi import APIRouter, Query

from app.models.escola import DependenciaAdministrativa, Localizacao
from app.models.matricula import Etapa
from app.services import escola_service, matricula_service

router = APIRouter(prefix="/consultas", tags=["Consultas avançadas"])


@router.get("/escolas", summary="Busca avançada de escolas ($or, $in, $ne, $and)")
def buscar_escolas(
    q: str | None = Query(None, description="Texto livre: procura no nome OU no município ($regex + $or)"),
    codigos_municipio: list[str] | None = Query(None, description="Vários códigos de município ($in)"),
    dependencias: list[DependenciaAdministrativa] | None = Query(None, description="Várias dependências ($in)"),
    excluir_dependencia: DependenciaAdministrativa | None = Query(None, description="Exclui uma dependência ($ne)"),
    localizacao: Localizacao | None = None,
    apenas_com_programas: bool = Query(False, description="Só escolas vinculadas a algum programa"),
    ordenar_por: str | None = Query(None, description="nome, uf, municipio, codigo_inep, dependencia_administrativa"),
    ordem: Literal["asc", "desc"] = "asc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
):
    return escola_service.buscar_escolas_avancado(
        q, codigos_municipio, dependencias, excluir_dependencia, localizacao,
        apenas_com_programas, ordenar_por, ordem, pagina, tamanho,
    )


@router.get("/matriculas", summary="Busca avançada de matrículas ($gt, $gte, $lt, $lte, $ne, $in, $and, $or)")
def buscar_matriculas(
    anos: list[int] | None = Query(None, description="Lista de anos ($in)"),
    ano_min: int | None = Query(None, description="$gte"),
    ano_max: int | None = Query(None, description="$lte"),
    etapas: list[Etapa] | None = Query(None, description="Lista de etapas ($in)"),
    ufs: list[str] | None = Query(None, description="Lista de UFs ($in)"),
    municipio: str | None = Query(None, description="Contém ($regex)"),
    excluir_dependencia: str | None = Query(None, description="$ne"),
    percentual_min: float | None = Query(None, ge=0, le=100, description="% de tempo integral >= valor ($gte)"),
    percentual_menor_que: float | None = Query(None, ge=0, le=100, description="% de tempo integral < valor ($lt)"),
    integral_maior_que: int | None = Query(None, ge=0, description="Matrículas em tempo integral > valor ($gt)"),
    modo: Literal["e", "ou"] = Query("e", description="Como combinar percentual_min e integral_maior_que: $and ou $or"),
    ordenar_por: str | None = Query(None, description="ano, etapa, uf, municipio, total_matriculas, matriculas_tempo_integral, percentual_tempo_integral"),
    ordem: Literal["asc", "desc"] = "desc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
):
    return matricula_service.buscar_matriculas_avancado(
        anos, ano_min, ano_max, etapas, ufs, municipio, excluir_dependencia,
        percentual_min, percentual_menor_que, integral_maior_que, modo,
        ordenar_por, ordem, pagina, tamanho,
    )
