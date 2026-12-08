from typing import Optional

from pydantic import BaseModel, Field

# Lista usada também como "whitelist" nas análises (evita campo arbitrário no pipeline).
RECURSOS_INFRAESTRUTURA = (
    "possui_biblioteca",
    "possui_laboratorio_informatica",
    "possui_laboratorio_ciencias",
    "possui_quadra_esportes",
    "possui_refeitorio",
    "possui_cozinha",
    "possui_internet",
    "possui_acessibilidade",
)


class InfraestruturaCreate(BaseModel):
    """Relação 1:1 com a escola. O código INEP vem da URL, não do corpo."""

    ano_referencia: int = Field(..., ge=2007, le=2100)
    possui_biblioteca: bool = False
    possui_laboratorio_informatica: bool = False
    possui_laboratorio_ciencias: bool = False
    possui_quadra_esportes: bool = False
    possui_refeitorio: bool = False
    possui_cozinha: bool = False
    possui_internet: bool = False
    possui_acessibilidade: bool = False


class InfraestruturaUpdate(BaseModel):
    ano_referencia: Optional[int] = Field(None, ge=2007, le=2100)
    possui_biblioteca: Optional[bool] = None
    possui_laboratorio_informatica: Optional[bool] = None
    possui_laboratorio_ciencias: Optional[bool] = None
    possui_quadra_esportes: Optional[bool] = None
    possui_refeitorio: Optional[bool] = None
    possui_cozinha: Optional[bool] = None
    possui_internet: Optional[bool] = None
    possui_acessibilidade: Optional[bool] = None
