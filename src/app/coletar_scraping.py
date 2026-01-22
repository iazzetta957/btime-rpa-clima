from __future__ import annotations
import os
import sys
from dotenv import load_dotenv

from src.casos_de_uso.coletar_e_salvar import CasoDeUsoColetarESalvar
from src.adaptadores.provedores.provedor_wttr_scraping import ProvedorWttrScraping
from src.adaptadores.repositorios.repositorio_csv import RepositorioCSV



def _env(nome: str, padrao: str) -> str:
    return os.getenv(nome, padrao).strip()


def main() -> int:
    """
    Script 1 (SCRAPING):
    - Coleta clima do site wttr.in
    - Gera um CSV padronizado em /saida
    """
    load_dotenv()

    pasta_saida = _env("PASTA_SAIDA", "saida")
    fuso = _env("FUSO_HORARIO", "America/Sao_Paulo")
    timeout = int(_env("HTTP_TIMEOUT_SEGUNDOS", "20"))
    max_tentativas = int(_env("MAX_TENTATIVAS", "4"))

    if len(sys.argv) < 3:
        print('Uso: python -m src.app.coletar_scraping "Sao Paulo" "BR"')
        return 2

    cidade = sys.argv[1]
    pais = sys.argv[2]

    provedor = ProvedorWttrScraping(timeout_segundos=timeout, max_tentativas=max_tentativas, fuso_horario=fuso)
    repositorio = RepositorioCSV(pasta_saida=pasta_saida)

    caso = CasoDeUsoColetarESalvar(provedor=provedor, repositorio=repositorio)
    caminho = caso.executar(cidade=cidade, pais=pais)

    print(f"[OK] CSV gerado: {caminho}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
