from __future__ import annotations

from abc import ABC, abstractmethod
from src.dominio.entidades import RegistroClima


class PortaProvedorClima(ABC):
    """
    Porta (contrato): qualquer provedor (scraping ou API) implementa isso.
    """

    @abstractmethod
    def obter_clima(self, cidade: str, pais: str) -> RegistroClima:
        """Retorna um RegistroClima normalizado."""
        raise NotImplementedError
