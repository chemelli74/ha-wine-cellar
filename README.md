# Beverage Cellar for Home Assistant

A local-first Home Assistant custom integration for organizing **non-alcoholic beverages** in a configurable cabinet.

## Current status

Early development. The backend and first Lovelace card iteration are committed, but this project has not yet been validated against a full Home Assistant test environment. Expect breaking changes.

## Backend

- Config flow for cabinet name, total capacity, shelf count and per-shelf capacity.
- Validation that the shelf count matches the capacity list and that shelf capacities sum to the total.
- Local persistent inventory using Home Assistant storage.
- Add, move, remove and search services.
- Sensors for stored items and available positions.
- Search service returns the configured shelf geometry for the frontend.

Example geometry: total capacity `24`, shelf count `3`, shelf capacities `8,8,8`.

## Lovelace card (first iteration)

The dependency-free custom card is in `www/beverage-cellar-card.js`; its TypeScript source is in `www/beverage-cellar-card.ts`.

For an initial manual test:

1. Copy `www/beverage-cellar-card.js` to `/config/www/beverage-cellar-card.js`.
2. In Home Assistant, open **Settings → Dashboards → Resources**.
3. Add a JavaScript module resource with URL `/local/beverage-cellar-card.js`.
4. Add a manual card to a dashboard:

```yaml
type: custom:beverage-cellar-card
title: Beverage cabinet
config_entry_id: YOUR_CONFIG_ENTRY_ID
show_notes: true
```

The card draws the configured shelves, shows occupied positions, highlights matching items during a search, and lists each matching item's shelf and slot. The card currently uses the inventory services for read-only display; direct add/move controls and a richer item editor are planned next.

## Services

All services require the `config_entry_id` of the configured cabinet.

- `beverage_cellar.add_item`: `name`, `shelf`, `slot`, optional `notes`.
- `beverage_cellar.move_item`: `item_id`, `shelf`, `slot`.
- `beverage_cellar.remove_item`: `item_id`.
- `beverage_cellar.search_items`: optional `query`; returns matching inventory entries and cabinet geometry.

Shelf and slot coordinates are one-based. A position can contain at most one item.

## Development principles

- No cloud service or external account required.
- No dependency on a specific cabinet manufacturer or appliance API.
- Validate total capacity against the sum of shelf capacities.
- Keep the data model independent from the visual presentation.

## Roadmap

- Add options flow for changing cabinet geometry safely.
- Add automated tests and run Home Assistant validation.
- Add direct item creation, movement and editing in the Lovelace card.
- Refine the cabinet illustration and responsive layout based on real cabinet dimensions.
