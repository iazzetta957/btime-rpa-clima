from __future__ import annotations

import random
import re
import time
from datetime import datetime
from typing import Optional

import requests
from bs4 import BeautifulSoup
from dateutil import tz

from src.dominio.entidades import RegistroClima
from src.dominio.erros import ErroProvedor, ErroParse
from src.portas.porta_provedor_clima import PortaProvedorClima


class ProvedorWttrScraping(PortaProvedorClima):
    """
    Provedor via Web Scraping (wttr.in).

    Técnicas aplicadas:
    - Headers realistas (reduz bloqueio simples)
    - Tentativas com backoff exponencial (robustez)
    - Detecção simples de bloqueio/captcha
    - Parse tolerante: se não achar um campo, retorna None
    """

    URL_BASE = "https://wttr.in"

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    ]

    def __init__(self, timeout_segundos: int, max_tentativas: int, fuso_horario: str):
        self.timeout_segundos = timeout_segundos
        self.max_tentativas = max_tentativas
        self.fuso_horario = fuso_horario

    def obter_clima(self, cidade: str, pais: str) -> RegistroClima:
        html = self._baixar_html_com_retry(cidade=cidade)
        return self._interpretar_html(html=html, cidade=cidade, pais=pais)

    def _baixar_html_com_retry(self, cidade: str) -> str:
        """
        Retry manual 
        Backoff exponencial: 1s, 2s, 4s, ...
        """
        ultima_excecao: Exception | None = None

        for tentativa in range(1, self.max_tentativas + 1):
            try:
                return self._baixar_html(cidade=cidade)
            except ErroProvedor as e:
                ultima_excecao = e
                # Espera antes de tentar de novo (backoff)
                espera = min(2 ** (tentativa - 1), 10)
                time.sleep(espera)

        raise ErroProvedor(f"Falha após {self.max_tentativas} tentativas: {ultima_excecao}")

    def _baixar_html(self, cidade: str) -> str:
        url = f"{self.URL_BASE}/{cidade}"

        # Parâmetros para HTML em PT e unidade métrica
        params = {"lang": "pt", "m": ""}

        headers = {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        }

        try:
            resp = requests.get(url, params=params, headers=headers, timeout=self.timeout_segundos)
        except requests.RequestException as e:
            # Erro de rede (vale retry)
            raise ErroProvedor(f"Falha de rede no scraping: {e}") from e

        # Bloqueio/rate limit
        if resp.status_code in (403, 429):
            raise ErroProvedor(f"Bloqueado/rate limit (HTTP {resp.status_code}).")

        if resp.status_code >= 400:
            raise ErroProvedor(f"HTTP inválido no scraping: {resp.status_code}")

        html = resp.text or ""
        if self._parece_bloqueio(html):
            raise ErroProvedor("Conteúdo suspeito (possível bloqueio/captcha).")

        return html

    def _parece_bloqueio(self, html: str) -> bool:
        texto = html.lower()
        sinais = ["captcha", "access denied", "cloudflare", "blocked", "robot"]
        return any(s in texto for s in sinais) or len(html) < 500

    def _interpretar_html(self, html: str, cidade: str, pais: str) -> RegistroClima:
        """
        Interpreta o HTML e tenta extrair:
        - temperatura (°C)
        - vento (km/h)
        - umidade (%)
        - descrição (texto)
        """
        try:
            soup = BeautifulSoup(html, "html.parser")
            texto = soup.get_text("\n", strip=True)

            temperatura = self._extrair_float(texto, r"(-?\d+(?:[.,]\d+)?)\s*°\s*C")
            vento = self._extrair_float(texto, r"(\d+(?:[.,]\d+)?)\s*km/h")
            umidade = self._extrair_float(texto, r"(\d+(?:[.,]\d+)?)\s*%")

            descricao = self._extrair_descricao(texto)

            agora = datetime.now(tz=tz.gettz(self.fuso_horario))

            return RegistroClima(
                coletado_em=agora,
                cidade=cidade,
                pais=pais,
                temperatura_c=temperatura,
                vento_kmh=vento,
                umidade_relativa_pct=umidade,
                descricao_clima=descricao,
                fonte="SCRAPING",
            )
        except Exception as e:
            raise ErroParse(f"Erro ao interpretar HTML do wttr.in: {e}") from e

    def _extrair_float(self, texto: str, padrao: str) -> Optional[float]:
        m = re.search(padrao, texto, flags=re.IGNORECASE)
        if not m:
            return None
        bruto = m.group(1).replace(",", ".")
        try:
            return float(bruto)
        except ValueError:
            return None

    def _extrair_descricao(self, texto: str) -> Optional[str]:
        candidatos = [
            "Céu limpo", "Ensolarado", "Nublado", "Parcialmente nublado",
            "Chuva", "Trovoada", "Nevoeiro", "Neblina"
        ]

        lower = texto.lower()
        for c in candidatos:
            if c.lower() in lower:
                return c

        # fallback simples: primeira linha curta
        for linha in texto.splitlines():
            linha = linha.strip()
            if 4 <= len(linha) <= 50 and any(ch.isalpha() for ch in linha):
                if not any(x in linha.lower() for x in ["km/h", "°c", "%", "forecast", "wttr"]):
                    return linha
        return None
