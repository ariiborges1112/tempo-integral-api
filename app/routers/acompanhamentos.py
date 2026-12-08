from datetime import date
from typing import Literal

from fastapi import APIRouter, Query, Response

from app.models.acompanhamento import (
    AcompanhamentoCreate,
    AcompanhamentoUpdate,
    Prioridade,
    StatusAcompanhamento,
)
from app.services import acompanhamento_service

router = APIRouter(prefix="/acompanhamentos", tags=["Acompanhamentos"])


@router.post("", status_code=201, summary="Registrar acompanhamento de uma escola")
def criar_acompanhamento(dados: AcompanhamentoCreate):
    return acompanhamento_service.criar_acompanhamento(dados)


@router.get("", summary="Listar acompanhamentos (inclui consulta por intervalo de datas)")
def listar_acompanhamentos(
    escola_codigo_inep: str | None = Query(None, pattern=r"^\d{8}$"),
    status: list[StatusAcompanhamento] | None = Query(None, description="Pode repetir: ?status=Pendente&status=Em andamento"),
    prioridade: Prioridade | None = None,
    campo_data: Literal["data_registro", "data_prevista", "data_atualizacao"] = "data_registro",
    data_inicio: date | None = Query(None, description="AAAA-MM-DD (inclusive)"),
    data_fim: date | None = Query(None, description="AAAA-MM-DD (inclusive)"),
    ordenar_por: str | None = Query(None, description="data_registro, data_prevista, status, prioridade, responsavel"),
    ordem: Literal["asc", "desc"] = "desc",
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(20, ge=1, le=100),
):
    return acompanhamento_service.listar_acompanhamentos(
        escola_codigo_inep, status, prioridade, campo_data, data_inicio, data_fim,
        ordenar_por, ordem, pagina, tamanho,
    )


@router.delete("", summary="Remover em massa por status (delete_many)")
def deletar_por_status(
    status: StatusAcompanhamento = Query(...),
    ate_data: date | None = Query(None, description="Só os registrados até essa data (AAAA-MM-DD)"),
):
    return acompanhamento_service.deletar_por_status(status, ate_data)


@router.get("/{acompanhamento_id}", summary="Buscar acompanhamento pelo id")
def buscar_acompanhamento(acompanhamento_id: str):
    return acompanhamento_service.buscar_acompanhamento(acompanhamento_id)


@router.patch("/{acompanhamento_id}", summary="Atualizar acompanhamento (parcial)")
def atualizar_acompanhamento(acompanhamento_id: str, dados: AcompanhamentoUpdate):
    return acompanhamento_service.atualizar_acompanhamento(acompanhamento_id, dados)


@router.delete("/{acompanhamento_id}", status_code=204, summary="Remover acompanhamento")
def deletar_acompanhamento(acompanhamento_id: str):
    acompanhamento_service.deletar_acompanhamento(acompanhamento_id)
    return Response(status_code=204)
