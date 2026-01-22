from __future__ import annotations

from dataclasses import dataclass
from src.portas.porta_provedor_clima import PortaProvedorClima
from src.portas.porta_repositorio import PortaRepositorio




@dataclass
class CasoDeUsoColetarESalvar:
    """
    Caso de uso (bem simples e direto):
    1) chama o provedor (scraping ou API)
    2) salva em CSV
    """

    provedor: PortaProvedorClima
    repositorio: PortaRepositorio

    def executar(self, cidade: str, pais: str) -> str:
        registro = self.provedor.obter_clima(cidade=cidade, pais=pais)
        return self.repositorio.salvar(registro)
