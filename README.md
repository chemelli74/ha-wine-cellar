# Beverage Cellar for Home Assistant

A local-first Home Assistant custom integration for organizing **non-alcoholic beverages** in a configurable cabinet.

## Current status

Backend scaffold committed. This is an early development version and has not yet been validated against a full Home Assistant test environment.

## Features in this increment

- Config flow for cabinet name, total capacity, shelf count and per-shelf capacity.
- Validation that the shelf count matches the capacity list and that shelf capacities sum to the total.
- Local persistent inventory using Home Assistant storage.
- Add, move, remove and search services.
- Sensors for stored items and available positions.

## Installation for development

Copy `custom_components/beverage_cellar` into the `custom_components` directory of a Home Assistant development instance, restart Home Assistant, then add **Beverage Cellar** from Settings → Devices & services.

Example geometry: total capacity `24`, shelf count `3`, shelf capacities `8,8,8`.

## Services

All services require the `config_entry_id` of the configured cabinet.

- `beverage_cellar.add_item`: `name`, `shelf`, `slot`, optional `notes`.
- `beverage_cellar.move_item`: `item_id`, `shelf`, `slot`.
- `beverage_cellar.remove_item`: `item_id`.
- `beverage_cellar.search_items`: optional `query`; returns matching inventory entries.

Shelf and slot coordinates are one-based. A position can contain at most one item.

## Roadmap

- Add options flow for changing cabinet geometry safely.
- Add translations and automated tests.
- Build a separate Lovelace card with a polished, responsive SVG cabinet view and item search.
