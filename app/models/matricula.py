from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

# Ajuste estas etapas ao que vocês realmente encontrarem nos dados do Censo.
Etapa = Literal[
    "Educação Infantil",
    "Ensino Fundamental - Anos Iniciais",
    "Ensino Fundamental - Anos Finais",
    "Ensino Médio",
]


class MatriculaCreate(BaseModel):
    """Entrada da API. uf, município, dependência e o percentual NÃO são enviados:
    o service copia da escola e calcula (assim os dados não ficam incoerentes)."""

    escola_codigo_inep: str = Field(..., pattern=r"^\d{8}$")  # referência -> escolas
    ano: int = Field(..., ge=2007, le=2100)
    etapa: Etapa
    total_matriculas: int = Field(..., ge=0)
    matriculas_tempo_integral: int = Field(..., ge=0)

    @model_validator(mode="after")
    def integral_nao_excede_total(self):
        if self.matriculas_tempo_integral > self.total_matriculas:
            raise ValueError("matriculas_tempo_integral não pode ser maior que total_matriculas.")
        return self


class MatriculaUpdate(BaseModel):
    total_matriculas: Optional[int] = Field(None, ge=0)
    matriculas_tempo_integral: Optional[int] = Field(None, ge=0)
