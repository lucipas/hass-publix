"""Deal model + watch-list matching. No HA imports; standalone-testable."""

from __future__ import annotations

import html
import json
import re
import urllib.parse
from dataclasses import dataclass, field


@dataclass
class Deal:
    title: str
    savings_text: str = ""
    price: float | None = None
    deal_type: str = ""  # bogo, b2g1, multi, price, percent_off, other
    valid_from: str | None = None
    valid_to: str | None = None
    url: str | None = None

    @property
    def key(self) -> str:
        """Stable identity for new-sale diffing across polls."""
        return f"{self.title.strip().lower()}|{self.savings_text.strip().lower()}"


@dataclass
class WatchResult:
    keyword: str
    deals: list[Deal] = field(default_factory=list)

    @property
    def on_sale(self) -> bool:
        return bool(self.deals)


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()


def matches_keyword(deal: Deal, keyword: str) -> bool:
    """All keyword words must appear in the deal title (order-free)."""
    title_words = set(_normalize(deal.title).split())
    return all(word in title_words for word in _normalize(keyword).split())


def match_watch_list(deals: list[Deal], watch_list: list[str]) -> list[WatchResult]:
    return [
        WatchResult(
            keyword=keyword,
            deals=[d for d in deals if matches_keyword(d, keyword)],
        )
        for keyword in watch_list
    ]


def new_sales(
    previous: list[WatchResult], current: list[WatchResult]
) -> list[WatchResult]:
    """Watched products with deals now that weren't on sale before.

    Returns WatchResults containing only the newly-appeared deals, so
    the event fires once per sale, not every poll. First poll
    (previous empty) reports nothing — no alert storm on startup.
    """
    if not previous:
        return []
    prev_keys = {
        result.keyword: {d.key for d in result.deals} for result in previous
    }
    fresh = []
    for result in current:
        known = prev_keys.get(result.keyword, set())
        new_deals = [d for d in result.deals if d.key not in known]
        if new_deals:
            fresh.append(WatchResult(keyword=result.keyword, deals=new_deals))
    return fresh


USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64; rv:161.0) Gecko/20100101 Firefox/161.0"
)

_TITLE_RE = re.compile(r'"title":\s*"([^"]+)",\s*"titleBrand"')
_ON_SALE_RE = re.compile(r'"onSale":\s*(true|false)')
_PRICE_LINE_RE = re.compile(r'"priceLine":\s*"([^"]*)"')
_PROMO_RE = re.compile(r'"specialPromotionDescription":\s*"([^"]*)"')
_SAVINGS_RE = re.compile(r'"savingsLine":\s*"([^"]*)"')


def store_cookie(store_number: str) -> str:
    """Build the Store cookie publix.com uses to select a store."""
    store = {
        "CreationDate": "2026-01-01T00:00:00.000Z",
        "StoreName": "",
        "StoreNumber": int(store_number),
        "Option": "A,C,F,K,N,O,R,T,Y",
        "ShortStoreName": "",
        "StoreCity": "",
        "StoreState": "",
        "StoreZip": "",
    }
    return "Store=" + urllib.parse.quote(json.dumps(store))


def parse_search_page(page_html: str) -> list[Deal]:
    """Extract on-sale products from a search page's embedded JSON."""
    text = html.unescape(page_html)
    deals = []
    for match in _TITLE_RE.finditer(text):
        segment = text[match.start() : match.start() + 4000]
        on_sale = _ON_SALE_RE.search(segment)
        if not on_sale or on_sale.group(1) != "true":
            continue
        price_line = _PRICE_LINE_RE.search(segment)
        promo = _PROMO_RE.search(segment)
        savings = _SAVINGS_RE.search(segment)
        price = None
        if price_line:
            digits = re.search(r"[\d.]+", price_line.group(1))
            if digits:
                price = float(digits.group(0))
        deals.append(
            Deal(
                title=match.group(1),
                savings_text=(
                    (savings.group(1) if savings else "")
                    or (promo.group(1) if promo else "")
                    or (price_line.group(1) if price_line else "")
                ),
                price=price,
            )
        )
    return deals


