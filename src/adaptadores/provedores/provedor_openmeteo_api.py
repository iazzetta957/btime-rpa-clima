from __future__ import annotations

import time
from datetime import datetime
from typing import Any

import requests
from dateutil import tz

from src.dominio.entidades import RegistroClima
from src.dominio.erros import ErroProvedor, ErroParse
from src.portas.porta_provedor_clima import PortaProvedorClima



class ProvedorOpenMeteoAPI(PortaProvedorClima):
    """
    Provedor via API pública (Open-Meteo).
    Fluxo:
    1) geocoding (cidade -> lat/lon)
    2) forecast/current (clima atual)
    """

    URL_GEO = "https://geocoding-api.open-meteo.com/v1/search"
    URL_API = "https://api.open-meteo.com/v1/forecast"

    def __init__(self, timeout_segundos: int, max_tentativas: int, fuso_horario: str):
        self.timeout_segundos = timeout_segundos
        self.max_tentativas = max_tentativas
        self.fuso_horario = fuso_horario

    def obter_clima(self, cidade: str, pais: str) -> RegistroClima:
        lat, lon = self._geocodificar_com_retry(cidade=cidade)
        payload = self._buscar_clima_com_retry(lat=lat, lon=lon)
        return self._normalizar(payload, cidade=cidade, pais=pais, lat=lat, lon=lon)

    def _geocodificar_com_retry(self, cidade: str) -> tuple[float, float]:
        ultima: Exception | None = None
        for tentativa in range(1, self.max_tentativas + 1):
            try:
                return self._geocodificar(cidade=cidade)
            except ErroProvedor as e:
                ultima = e
                time.sleep(min(2 ** (tentativa - 1), 10))
        raise ErroProvedor(f"Geocoding falhou após {self.max_tentativas} tentativas: {ultima}")

    def _buscar_clima_com_retry(self, lat: float, lon: float) -> dict[str, Any]:
        ultima: Exception | None = None
        for tentativa in range(1, self.max_tentativas + 1):
            try:
                return self._buscar_clima(lat=lat, lon=lon)
            except ErroProvedor as e:
                ultima = e
                time.sleep(min(2 ** (tentativa - 1), 10))
        raise ErroProvedor(f"Open-Meteo falhou após {self.max_tentativas} tentativas: {ultima}")

    def _geocodificar(self, cidade: str) -> tuple[float, float]:
        params = {"name": cidade, "count": 1, "language": "pt", "format": "json"}

        try:
            r = requests.get(self.URL_GEO, params=params, timeout=self.timeout_segundos)
        except requests.RequestException as e:
            raise ErroProvedor(f"Falha de rede no geocoding: {e}") from e

        if r.status_code in (403, 429):
            raise ErroProvedor(f"Bloqueado/rate limit no geocoding (HTTP {r.status_code}).")

        if r.status_code >= 400:
            raise ErroProvedor(f"Erro HTTP geocoding: {r.status_code}")

        data = r.json()
        resultados = data.get("results") or []
        if not resultados:
            raise ErroProvedor(f"Geocoding sem resultado para: {cidade}")

        item = resultados[0]
        return float(item["latitude"]), float(item["longitude"])

    def _buscar_clima(self, lat: float, lon: float) -> dict[str, Any]:
        params = {
            "latitude": lat,
            "longitude": lon,
            "timezone": self.fuso_horario,
            "current_weather": "true",
            "current": "relative_humidity_2m",
        }

        try:
            r = requests.get(self.URL_API, params=params, timeout=self.timeout_segundos)
        except requests.RequestException as e:
            raise ErroProvedor(f"Falha de rede na Open-Meteo: {e}") from e

        if r.status_code in (403, 429):
            raise ErroProvedor(f"Bloqueado/rate limit Open-Meteo (HTTP {r.status_code}).")

        if r.status_code >= 400:
            raise ErroProvedor(f"Erro HTTP Open-Meteo: {r.status_code}")

        return r.json()

    def _normalizar(
        self,
        payload: dict[str, Any],
        cidade: str,
        pais: str,
        lat: float,
        lon: float,
    ) -> RegistroClima:
        try:
            cw = payload.get("current_weather") or {}
            current = payload.get("current") or {}

            temperatura = cw.get("temperature")
            vento_kmh = cw.get("windspeed")
            umidade = current.get("relative_humidity_2m")

            coletado_em_raw = cw.get("time")
            if coletado_em_raw:
                coletado_em = datetime.fromisoformat(coletado_em_raw).replace(
                    tzinfo=tz.gettz(self.fuso_horario)
                )
            else:
                coletado_em = datetime.now(tz=tz.gettz(self.fuso_horario))

            descricao = self._weathercode_para_pt(cw.get("weathercode"))

            return RegistroClima(
                coletado_em=coletado_em,
                cidade=cidade,
                pais=pais,
                latitude=lat,
                longitude=lon,
                temperatura_c=float(temperatura) if temperatura is not None else None,
                vento_kmh=float(vento_kmh) if vento_kmh is not None else None,
                umidade_relativa_pct=float(umidade) if umidade is not None else None,
                descricao_clima=descricao,
                fonte="API",
            )
        except Exception as e:
            raise ErroParse(f"Erro ao normalizar Open-Meteo: {e}") from e

    def _weathercode_para_pt(self, code: int | None) -> str | None:
        if code is None:
            return None
        mapa = {
            0: "Céu limpo",
            1: "Predominantemente limpo",
            2: "Parcialmente nublado",
            3: "Nublado",
            45: "Nevoeiro",
            51: "Garoa fraca",
            61: "Chuva fraca",
            63: "Chuva moderada",
            65: "Chuva forte",
            80: "Pancadas fracas",
            95: "Trovoada",
        }
        return mapa.get(int(code), f"WeatherCode {code}")
