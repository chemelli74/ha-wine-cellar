# Beverage Cellar for Home Assistant

A local-first Home Assistant custom integration for organizing **non-alcoholic beverages** in a configurable cabinet.

## Scope

This project is for non-alcoholic drinks only. It provides a configurable physical layout and an inventory that lets users find an item by name and see its stored position.

- Configure cabinet capacity and the number of shelves.
- Configure the capacity of each shelf independently.
- Record, edit, move, and remove non-alcoholic beverage items.
- Search the inventory by name and identify the shelf and slot.
- Keep inventory data locally in Home Assistant.

## Planned architecture

- `custom_components/beverage_cellar/`: Home Assistant integration, config flow, storage and services.
- `www/`: optional Lovelace card, built separately from the integration backend.
- The frontend will render a cabinet illustration as an interactive SVG, driven by the configured shelf geometry rather than a fixed mock-up.

## Development principles

- No cloud service or external account required.
- No dependency on a specific cabinet manufacturer or appliance API.
- Validate total capacity against the sum of shelf capacities.
- Keep the data model independent from the visual presentation.

## Status

Initial project scaffold in progress.
