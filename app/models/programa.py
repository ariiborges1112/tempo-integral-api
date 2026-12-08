from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

Esfera = Literal["Federal", "Estadual", "Municipal"]


class ProgramaCreate(BaseModel):
    nome: str = Field(..., min_length=3, max_length=150)
    descricao: str = Field(..., min_length=3, max_length=1000)
    esfera: Esfera
    orgao_responsavel: str = Field(..., min_length=2, max_length=150)
    publico_alvo: str = Field(..., min_length=2, max_length=200)
    ano_inicio: int = Field(..., ge=2000, le=2100)
    ano_fim: Optional[int] = Field(None, ge=2000, le=2100)
    ativo: bool = True

    @model_validator(mode="after")
    def fim_depois_do_inicio(self):
        if self.ano_fim is not None and self.ano_fim < self.ano_inicio:
            raise ValueError("ano_fim não pode ser anterior a ano_inicio.")
        return self


class ProgramaUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=3, max_length=150)
    descricao: Optional[str] = Field(None, min_length=3, max_length=1000)
    esfera: Optional[Esfera] = None
    orgao_responsavel: Optional[str] = Field(None, min_length=2, max_length=150)
    publico_alvo: Optional[str] = Field(None, min_length=2, max_length=200)
    ano_inicio: Optional[int] = Field(None, ge=2000, le=2100)
    ano_fim: Optional[int] = Field(None, ge=2000, le=2100)
    ativo: Optional[bool] = None
