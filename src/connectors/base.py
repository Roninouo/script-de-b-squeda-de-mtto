"""Clases base para conectores de fuentes de empleo."""
from __future__ import annotations

import os
import random
import time
from datetime import datetime
from typing import Iterable, Optional

import httpx

from ..core.models import JobOffer
from ..utils.logger import get_logger

logger = get_logger(__name__)

__all__ = ["BaseConnector"]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.4 Safari/605.1.15",
]
BASE_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
}


class BaseConnector:
    nombre: str = "base"
    _client: Optional[httpx.Client] = None

    def __init__(self) -> None:
        headers = BASE_HEADERS.copy()
        headers["User-Agent"] = random.choice(USER_AGENTS)

        http_proxy = os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
        https_proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
        proxies = None
        if http_proxy or https_proxy:
            proxies = {}
            if http_proxy:
                proxies["http://"] = http_proxy
            if https_proxy:
                proxies["https://"] = https_proxy

        self._client = httpx.Client(
            headers=headers,
            http2=False,
            follow_redirects=True,
            timeout=httpx.Timeout(30.0),
            proxies=proxies,
        )

    def buscar(self, config) -> Iterable[JobOffer]:  # noqa: ANN001
        raise NotImplementedError

    def _get(
        self,
        url: str,
        params: dict | None = None,
        referer: str | None = None,
        headers_override: dict | None = None,
    ) -> httpx.Response:
        assert self._client is not None
        # Build per-request headers without mutating client defaults
        base_headers = self._client.headers.copy()
        base_headers["User-Agent"] = random.choice(USER_AGENTS)
        if referer:
            base_headers["Referer"] = referer
        else:
            base_headers.pop("Referer", None)
        if headers_override:
            base_headers.update(headers_override)

        last_exc = None
        for intento in range(1, 3):
            try:
                resp = self._client.get(url, params=params, headers=base_headers)
                logger.debug(f"GET {resp.status_code} {resp.url}")
                resp.raise_for_status()
                time.sleep(random.uniform(1.0, 2.5))
                return resp
            except httpx.HTTPStatusError as exc:  # noqa: PERF203
                last_exc = exc
                if exc.response.status_code == 403 and intento == 1:
                    time.sleep(random.uniform(1.5, 3.0))
                    base_headers["User-Agent"] = random.choice(USER_AGENTS)
                    continue
                raise
            except httpx.HTTPError as exc:
                last_exc = exc
                time.sleep(random.uniform(1.0, 2.0))
                continue
        if last_exc:
            raise last_exc
        raise RuntimeError("Error desconocido realizando GET")

    @staticmethod
    def _limpiar_texto(texto: str | None) -> str:
        if not texto:
            return ""
        return " ".join(texto.strip().split())

    @staticmethod
    def _parse_fecha(fecha_str: str | None) -> datetime | None:
        if not fecha_str:
            return None
        try:
            return datetime.fromisoformat(fecha_str)
        except ValueError:
            return None
