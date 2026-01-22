from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class RegistroClima(BaseModel):
    """
    Modelo padronizado do dado final.
    Tanto o scraping quanto a API DEVEM retornar este formato.
    Assim o CSV sai igual para os dois scripts.
    """

    coletado_em: datetime = Field(..., description="Data/hora da coleta (com timezone)")
    cidade: str
    pais: str

    latitude: float | None = None
    longitude: float | None = None

    temperatura_c: float | None = None
    umidade_relativa_pct: float | None = None
    vento_kmh: float | None = None

    descricao_clima: str | None = None

    # "SCRAPING" ou "API"
    fonte: str
