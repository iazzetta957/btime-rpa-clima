from __future__ import annotations

from abc import ABC, abstractmethod
from src.dominio.entidades import RegistroClima


class PortaRepositorio(ABC):
    """
    Porta do repositório: define como persistir o RegistroClima.
    Aqui será CSV, mas poderia ser banco, S3 etc.
    """

    @abstractmethod
    def salvar(self, registro: RegistroClima) -> str:
        """Salva e retorna o caminho do arquivo."""
        raise NotImplementedError
