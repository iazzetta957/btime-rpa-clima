from __future__ import annotations

import csv
import os
from datetime import datetime
from pathlib import Path

from src.dominio.entidades import RegistroClima
from src.portas.porta_repositorio import PortaRepositorio



class RepositorioCSV(PortaRepositorio):
    """
    Repositório que grava 1 linha em CSV (com header).
    Mantém as colunas em português, iguais para os 2 scripts.
    """

    def __init__(self, pasta_saida: str):
        self.pasta_saida = pasta_saida

    def salvar(self, registro: RegistroClima) -> str:
        # Garante que a pasta exista
        Path(self.pasta_saida).mkdir(parents=True, exist_ok=True)

        # Nome do arquivo com timestamp
        cidade_slug = registro.cidade.strip().lower().replace(" ", "_")
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome = f"clima_{cidade_slug}_{ts}.csv"
        caminho = os.path.join(self.pasta_saida, nome)

        colunas = [
            "coletado_em",
            "cidade",
            "pais",
            "latitude",
            "longitude",
            "temperatura_c",
            "umidade_relativa_pct",
            "vento_kmh",
            "descricao_clima",
            "fonte",
        ]

        with open(caminho, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=colunas)
            writer.writeheader()
            writer.writerow({
                "coletado_em": registro.coletado_em.isoformat(),
                "cidade": registro.cidade,
                "pais": registro.pais,
                "latitude": registro.latitude,
                "longitude": registro.longitude,
                "temperatura_c": registro.temperatura_c,
                "umidade_relativa_pct": registro.umidade_relativa_pct,
                "vento_kmh": registro.vento_kmh,
                "descricao_clima": registro.descricao_clima,
                "fonte": registro.fonte,
            })

        return caminho
