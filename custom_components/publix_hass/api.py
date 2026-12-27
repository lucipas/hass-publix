"""Data source for Publix savings.

Publix has no public API, but the search page is server-side rendered
with product JSON embedded (title/onSale/priceLine/...), and the store
is selected with a ``Store`` cookie. Verified live 2026-12-27 from a
home IP: GET publix.com/search?searchTerm=tacos with a Store cookie
for a real store returned 48 products, 2 on sale with prices.

Caveats:
- Akamai bot protection blocks datacenter IPs (Access Denied from a
  cloud VM). HA at home should be fine.
- One search request per watched keyword.
- Prices exist only for on-sale items — exactly what we need.

Scavio (paid scraper API) remains as a fallback source.
"""

from __future__ import annotations

import urllib.parse

import aiohttp

from .models import USER_AGENT, Deal, parse_search_page, store_cookie

class PublixApiError(Exception):
    pass


class PublixSearchClient:
    """Direct publix.com search, one request per keyword."""

    def __init__(self, session: aiohttp.ClientSession, store_number: str) -> None:
        self._session = session
        self._store = store_number

    async def async_fetch_deals(self, keywords: list[str]) -> list[Deal]:
        deals: list[Deal] = []
        seen: set[str] = set()
        for keyword in keywords:
            url = "https://www.publix.com/search?" + urllib.parse.urlencode(
                {"searchTerm": keyword, "srt": "products"}
            )
            async with self._session.get(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Cookie": store_cookie(self._store),
                },
            ) as response:
                if response.status in (401, 403):
                    raise PublixApiError(
                        "Publix blocked the request (bot protection); "
                        "try the Scavio source"
                    )
                response.raise_for_status()
                page = await response.text()
            for deal in parse_search_page(page):
                if deal.key not in seen:
                    seen.add(deal.key)
                    deals.append(deal)
        return deals


class ScavioClient:
    """Scavio Publix API (paid fallback, documented shape)."""

    URL = "https://api.scavio.dev/api/v1/publix/weekly-ad"

    def __init__(
        self, session: aiohttp.ClientSession, store_number: str, api_key: str
    ) -> None:
        self._session = session
        self._store = store_number
        self._api_key = api_key

    async def async_fetch_deals(self, keywords: list[str]) -> list[Deal]:
        async with self._session.post(
            self.URL,
            json={"store_id": self._store},
            headers={"Authorization": f"Bearer {self._api_key}"},
        ) as response:
            if response.status == 401:
                raise PublixApiError("invalid Scavio API key")
            response.raise_for_status()
            payload = await response.json()
        return parse_scavio_payload(payload)


def parse_scavio_payload(payload: dict) -> list[Deal]:
    data = payload.get("data", payload)
    items = data.get("items") or data.get("deals") or []
    deals = []
    for item in items:
        deals.append(
            Deal(
                title=item.get("title") or item.get("name", ""),
                savings_text=item.get("savings_text", ""),
                price=item.get("sale_price") or item.get("price"),
                deal_type=item.get("deal_type", ""),
                valid_from=item.get("valid_from")
                or data.get("ad", {}).get("start_date"),
                valid_to=item.get("valid_to") or data.get("ad", {}).get("end_date"),
                url=item.get("url"),
            )
        )
    return [d for d in deals if d.title]
