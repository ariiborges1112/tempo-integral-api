from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

DependenciaAdministrativa = Literal["Federal", "Estadual", "Municipal", "Privada"]
Localizacao = Literal["Urbana", "Rural"]


def _normalizar_uf(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.upper()
    if not valor.isalpha():
        raise ValueError("A UF deve conter apenas letras (ex.: CE).")
    return valor


class EscolaCreate(BaseModel):
    codigo_inep: str = Field(..., pattern=r"^\d{8}$", examples=["23000001"])
    nome: str = Field(..., min_length=3, max_length=200)
    uf: str = Field(..., min_length=2, max_length=2, examples=["CE"])
    codigo_municipio: str = Field(..., pattern=r"^\d{7}$", examples=["2301000"])
    municipio: str = Field(..., min_length=2, max_length=100)
    dependencia_administrativa: DependenciaAdministrativa
    localizacao: Localizacao
    situacao_funcionamento: str = Field("Em atividade", max_length=50)
    etapas_oferecidas: list[str] = Field(default_factory=list)
    # N:N com programas: lista de _id (str) de documentos da coleção "programas".
    programa_ids: list[str] = Field(default_factory=list)

    _uf = field_validator("uf")(_normalizar_uf)


class EscolaUpdate(BaseModel):
    """Todos os campos são opcionais (PATCH). codigo_inep não pode ser alterado."""

    nome: Optional[str] = Field(None, min_length=3, max_length=200)
    uf: Optional[str] = Field(None, min_length=2, max_length=2)
    codigo_municipio: Optional[str] = Field(None, pattern=r"^\d{7}$")
    municipio: Optional[str] = Field(None, min_length=2, max_length=100)
    dependencia_administrativa: Optional[DependenciaAdministrativa] = None
    localizacao: Optional[Localizacao] = None
    situacao_funcionamento: Optional[str] = Field(None, max_length=50)
    etapas_oferecidas: Optional[list[str]] = None

    _uf = field_validator("uf")(_normalizar_uf)
