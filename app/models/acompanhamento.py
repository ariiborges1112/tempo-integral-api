from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

StatusAcompanhamento = Literal["Pendente", "Em andamento", "Concluído", "Cancelado"]
Prioridade = Literal["Baixa", "Média", "Alta"]


class AcompanhamentoCreate(BaseModel):
    escola_codigo_inep: str = Field(..., pattern=r"^\d{8}$")  # referência -> escolas
    acao: str = Field(..., min_length=3, max_length=150)
    descricao: str = Field(..., min_length=3, max_length=1000)
    responsavel: str = Field(..., min_length=2, max_length=100)
    status: StatusAcompanhamento = "Pendente"
    prioridade: Prioridade = "Média"
    data_prevista: Optional[datetime] = None
    # data_registro e data_atualizacao são preenchidas pelo servidor.


class AcompanhamentoUpdate(BaseModel):
    acao: Optional[str] = Field(None, min_length=3, max_length=150)
    descricao: Optional[str] = Field(None, min_length=3, max_length=1000)
    responsavel: Optional[str] = Field(None, min_length=2, max_length=100)
    status: Optional[StatusAcompanhamento] = None
    prioridade: Optional[Prioridade] = None
    data_prevista: Optional[datetime] = None
