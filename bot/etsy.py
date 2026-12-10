"""Read-only Etsy Open API v3 client (public endpoints only, API key from .env).

Keys come from ETSY_API_KEYSTRING and ETSY_SHARED_SECRET and are never logged
or printed. Calls are spaced to stay under Etsy's rate limit, and a 429 answer
waits and retries.
"""
from __future__ import annotations

import logging
import os
import time
from typing import Any

import requests

log = logging.getLogger(__name__)

BASE = "https://openapi.etsy.com/v3/application"
MIN_INTERVAL_S = 0.25            # at most 4 calls a second (Etsy allows more; stay polite)
TIMEOUT_S = 30


class EtsyError(Exception):
    """The Etsy API could not be reached or refused the request."""


class EtsyClient:
    def __init__(self, keystring: str | None = None, secret: str | None = None,
                 session: requests.Session | None = None):
        self._key = keystring or os.environ.get("ETSY_API_KEYSTRING", "").strip()
        self._secret = secret or os.environ.get("ETSY_SHARED_SECRET", "").strip()
        if not self._key:
            raise EtsyError("ETSY_API_KEYSTRING is missing in .env.")
        self._session = session or requests.Session()
        self._last = 0.0
        # Etsy accepts "keystring:shared_secret" (current) or the keystring alone (older apps)
        self._headers = [f"{self._key}:{self._secret}"] if self._secret else []
        self._headers.append(self._key)

    def get(self, path: str, **params: Any) -> dict:
        for attempt in range(4):
            wait = MIN_INTERVAL_S - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                response = self._session.get(f"{BASE}{path}", params=params, timeout=TIMEOUT_S,
                                             headers={"x-api-key": self._headers[0]})
            except requests.RequestException as exc:
                raise EtsyError(f"Could not reach the Etsy API: {exc.__class__.__name__}") from None
            if response.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            if response.status_code in (401, 403) and len(self._headers) > 1:
                self._headers.pop(0)                       # try the other key format once
                continue
            if response.status_code != 200:
                raise EtsyError(f"Etsy API {path} answered HTTP {response.status_code}.")
            return response.json()
        raise EtsyError(f"Etsy API {path}: rate limited, try again later.")

    def search(self, keywords: str, limit: int = 25) -> list[dict]:
        return self.get("/listings/active", keywords=keywords, limit=limit, sort_on="score").get("results", [])

    def listing(self, listing_id: int) -> dict:
        return self.get(f"/listings/{listing_id}")

    def shop(self, shop_id: int) -> dict:
        return self.get(f"/shops/{shop_id}")

    def shop_by_name(self, name: str) -> dict:
        """The shop whose name matches exactly (case ignored)."""
        for shop in self.get("/shops", shop_name=name, limit=25).get("results", []):
            if shop.get("shop_name", "").lower() == name.lower():
                return shop
        raise EtsyError(f"No Etsy shop named '{name}'.")

    def shop_listings(self, shop_id: int, limit: int = 100, offset: int = 0) -> list[dict]:
        return self.get(f"/shops/{shop_id}/listings/active", limit=limit, offset=offset).get("results", [])

    def images(self, listing_id: int) -> list[dict]:
        return self.get(f"/listings/{listing_id}/images").get("results", [])
