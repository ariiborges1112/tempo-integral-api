"""Endpoints de estatísticas (aggregate). A lógica fica em services/analise_service.py."""
from typing import Literal

from fastapi import APIRouter, Query

from app.models.matricula import Etapa
from app.services import analise_service

router = APIRouter(prefix="/analises", tags=["Análises"])


@router.get("/estatisticas", summary="Contagem, soma, média, mínimo e máximo")
def estatisticas(ano: int | None = Query(None, ge=2007)):
    return analise_service.estatisticas_gerais(ano)


@router.get("/evolucao", summary="Evolução anual do % de matrículas em tempo integral")
def evolucao(
    uf: str | None = Query(None, min_length=2, max_length=2),
    codigo_municipio: str | None = Query(None, pattern=r"^\d{7}$"),
    etapa: Etapa | None = None,
):
    return analise_service.evolucao_tempo_integral(uf, codigo_municipio, etapa)


@router.get("/ranking-municipios", summary="Ranking de municípios por % de tempo integral")
def ranking_municipios(
    ano: int = Query(..., ge=2007),
    etapa: Etapa | None = None,
    uf: str | None = Query(None, min_length=2, max_length=2),
    minimo_matriculas: int = Query(100, ge=0, description="Ignora municípios com poucas matrículas"),
    limite: int = Query(10, ge=1, le=100),
):
    return analise_service.ranking_municipios(ano, etapa, uf, minimo_matriculas, limite)


@router.get("/variacao-municipios", summary="Municípios que mais cresceram (ou caíram) entre dois anos")
def variacao_municipios(
    ano_inicial: int = Query(..., ge=2007),
    ano_final: int = Query(..., ge=2007),
    uf: str | None = Query(None, min_length=2, max_length=2),
    sentido: Literal["crescimento", "queda"] = "crescimento",
    limite: int = Query(10, ge=1, le=100),
):
    return analise_service.variacao_municipios(ano_inicial, ano_final, uf, sentido, limite)


@router.get("/por-infraestrutura", summary="Tempo integral em escolas COM x SEM um recurso ($lookup)")
def por_infraestrutura(
    ano: int = Query(..., ge=2007),
    recurso: str = Query(..., description="Ex.: possui_biblioteca, possui_internet, possui_refeitorio"),
):
    return analise_service.comparacao_por_infraestrutura(ano, recurso)


@router.get("/por-localizacao", summary="Tempo integral em escolas urbanas x rurais ($lookup)")
def por_localizacao(ano: int = Query(..., ge=2007)):
    return analise_service.comparacao_por_localizacao(ano)
