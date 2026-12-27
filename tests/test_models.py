"""Standalone tests for matching + new-sale diffing (no HA imports)."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).parent.parent / "custom_components" / "publix_hass")
)

from models import Deal, match_watch_list, matches_keyword, new_sales  # noqa: E402

DEALS = [
    Deal(title="Publix Chicken Tender Sub", savings_text="Save $2.00", price=9.99),
    Deal(title="Ben & Jerry's Ice Cream 16 oz", savings_text="Buy 1 Get 1 FREE", deal_type="bogo"),
    Deal(title="Ground Beef 80% Lean", savings_text="Save $1.50/lb"),
]


def test_matches_all_words_order_free():
    assert matches_keyword(DEALS[0], "tender chicken")
    assert matches_keyword(DEALS[1], "ben jerry ice cream")
    assert not matches_keyword(DEALS[1], "ben jerry gelato")
    assert not matches_keyword(DEALS[2], "chicken")


def test_match_watch_list():
    results = match_watch_list(DEALS, ["chicken tender", "salmon"])
    assert results[0].on_sale and len(results[0].deals) == 1
    assert not results[1].on_sale


def test_new_sales_first_poll_silent():
    current = match_watch_list(DEALS, ["chicken tender"])
    assert new_sales([], current) == []


def test_new_sales_fires_once():
    before = match_watch_list([], ["chicken tender", "ben jerry"])
    after = match_watch_list(DEALS, ["chicken tender", "ben jerry"])
    fresh = new_sales(before, after)
    assert {r.keyword for r in fresh} == {"chicken tender", "ben jerry"}
    # Same deals next poll: nothing new.
    assert new_sales(after, after) == []


def test_new_sales_partial():
    before = match_watch_list(DEALS[:1], ["chicken tender", "ben jerry"])
    after = match_watch_list(DEALS, ["chicken tender", "ben jerry"])
    fresh = new_sales(before, after)
    assert [r.keyword for r in fresh] == ["ben jerry"]


def test_parse_search_page():
    import html as html_mod
    import json as json_mod
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent / "custom_components" / "publix_hass"))
    from models import parse_search_page, store_cookie

    product = {
        "title": "Mission Super Soft Soft Taco Flour Tortillas",
        "titleBrand": "Mission",
        "onSale": True,
        "priceLine": "$9.49",
        "specialPromotionDescription": None,
    }
    other = dict(product, title="Regular Item", onSale=False, priceLine=None)
    page = html_mod.escape(json_mod.dumps([product, other]), quote=True)
    deals = parse_search_page(page)
    assert len(deals) == 1
    assert deals[0].title.startswith("Mission")
    assert deals[0].price == 9.49
    assert store_cookie("123").startswith("Store=")
