# Publix Sale Watch (Home Assistant)

Watch products at your Publix store; when one goes on sale, fire an
event you can automate on.

## How it works

- Config: store number + a watch list (keywords, comma separated, e.g.
  `chicken tender sub`, `ben & jerry`)
- Polls the store's savings (weekly ad + Extra Savings + BOGO) on an
  interval (default 6 h; ads flip Wed/Thu depending on store)
- `binary_sensor.publix_<keyword>_on_sale` per watched product, with
  matched deals in attributes
- Event **`publix_hass_sale_started`** fires once when a watched product
  newly appears on sale (not every poll), with `product` in the payload.
  In the automation editor, the Publix Sale Watch device offers a
  separate **"<product> goes on sale"** device trigger per watched item,
  so chicken tendies and ground beef get their own automations.
  Or trigger on the event directly and filter:

```yaml
automation:
  - alias: Publix sale alert
    trigger:
      - platform: event
        event_type: publix_hass_sale_started
    action:
      - service: notify.mobile_app
        data:
          message: >
            {{ trigger.event.data.product }} is on sale at Publix:
            {{ trigger.event.data.deals[0].title }}
            ({{ trigger.event.data.deals[0].savings_text }})
```

## Data source — read this

Publix has **no public API**. Prices only exist for on-sale items,
which is exactly what this needs. Options, in order of preference:

1. **Direct publix.com search** — the search page is server-side
   rendered with product JSON embedded (`title`/`onSale`/`priceLine`),
   store selected via a `Store` cookie. Verified live 2026-12-27 from
   a home IP (a real store, "tacos": 48 products, 2 on sale with prices).
   Akamai blocks datacenter IPs, so HA must run at home. One request
   per watched keyword.
2. **Paid scraper APIs** (Scavio, API.SH, Apify actors) — ~$1/1000
   calls; at 4 polls/day that's pennies a month. Reliable.
3. **DOM scraping with a real browser** — heavy for HA.

The client is behind a small interface (`api.py`) so the source can be
swapped without touching entities/events.

## Status: scaffold

- Config flow, coordinator, binary sensors, event diffing: written
- Keyword matching + new-sale detection: tested standalone
- Live fetch verified against a real store search results; full
  integration install in HA not yet done
