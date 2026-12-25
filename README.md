# Beverage Cellar for Home Assistant

A Home Assistant custom integration and Lovelace card for keeping track of what is in a cabinet of **non-alcoholic beverages**: which drinks you have, and exactly which shelf and position each one is in.

You describe your cabinet once (how many shelves, how many positions on each), then add, move and find drinks on a picture of that cabinet. Search for a drink and its position lights up.

Everything stays local: no cloud service, no account, no dependency on a cabinet brand.

![The card with a search for "juice": both juices glow and show their shelf and position](docs/images/card-search.jpg)

## Features

- **Any cabinet layout**: from 1 to 30 shelves, each with its own number of positions (up to 500 positions in total).
- **A picture of the cabinet**: shelves top to bottom, every position visible, each drink drawn as a bottle with its name.
- **Search**: type part of a name or note. Matching drinks glow and show a shelf/position badge, everything else dims, and the first match scrolls into view.
- **Add**: select an empty position, type a name and optional notes.
- **Edit**: change the name or notes of a drink.
- **Move**: drag a drink to another position on desktop, or use **Move** and then tap the new position. Dropping on an occupied position swaps the two drinks.
- **Remove**, with a confirmation step.
- **Details** of the selected position: name, notes and location.
- **Counters**: occupied and free positions, in the card and as sensors.
- **Live**: the card updates as soon as the inventory changes, from any device, action or automation.
- **Desktop and mobile**: the side panel moves under the cabinet on narrow screens, and very wide shelves scroll sideways.
- **Translated**: English and Italian, for the integration and the card.

| Adding a drink to an empty position | On a phone |
| --- | --- |
| ![Selecting an empty position opens the add form](docs/images/card-add.jpg) | ![The card on a narrow screen, searching for "water"](docs/images/card-mobile.jpg) |

## Requirements

Home Assistant **2026.10** or later.

## Installation

### HACS

1. In HACS, open the menu (⋮) and select **Custom repositories**.
2. Add `https://github.com/chemelli74/ha-wine-cellar` with the type **Integration**.
3. Find **Beverage Cellar** in HACS and download it.
4. Restart Home Assistant.

### Manual

1. Copy the `custom_components/beverage_cellar` folder of this repository into the `custom_components` folder of your Home Assistant configuration, so you get `<config>/custom_components/beverage_cellar/manifest.json`.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration** and select **Beverage Cellar**.
2. Fill in:

   | Field | Meaning | Example |
   | --- | --- | --- |
   | Cabinet name | Name of the device and title of the card. | `Kitchen cabinet` |
   | Number of shelves | How many shelves the cabinet has. | `3` |
   | Total capacity | Positions in the whole cabinet. It must equal the sum of the shelf capacities. | `20` |
   | Capacity of each shelf | Positions per shelf, separated by commas, **from the top shelf down**. | `8, 6, 6` |

The form checks that the number of capacities matches the number of shelves and that they add up to the total capacity.

Add the integration again for each extra cabinet.

### Changing a cabinet later

Open the integration and select **Configure** to rename the cabinet or change its shelves. Every drink keeps its shelf and position. If the new layout would leave a drink without a position, for example when you remove a shelf or shrink one, the change is refused and the form lists those drinks, so you can move or remove them first.

## The Lovelace card

The integration serves the card and registers it in the dashboards by itself. **You don't need to add a dashboard resource.** After installing, reload the browser page once.

> **Updating from 0.1.0?** Remove the old `/local/beverage-cellar-card.js` resource from **Settings → Dashboards → ⋮ → Resources** and delete `<config>/www/beverage-cellar-card.js`. An old copy that loads first would hide the new card.

Add it with **Add card → Beverage Cellar**, or in YAML:

```yaml
type: custom:beverage-cellar-card
```

With one cabinet, that is all. With several, choose the cabinet:

```yaml
type: custom:beverage-cellar-card
config_entry_id: 01JF8Y0ZQ3V3C9W1M2N4P5R6S7
title: Kitchen drinks
show_notes: true
```

| Option | Default | Description |
| --- | --- | --- |
| `config_entry_id` | the only cabinet | Which cabinet to show. Required when there is more than one. |
| `title` | the cabinet name | Title above the cabinet. |
| `show_notes` | `true` | Show the notes of the selected drink. |

To find a `config_entry_id`, add the card without one: when there are several cabinets, it lists the name and ID of each. You can also pick the cabinet in any Beverage Cellar action in the action editor and switch to YAML mode.

### Using the card

- **Select an empty position (+)** to add a drink there.
- **Select a drink** to see its details, with **Edit**, **Move** and **Remove**.
- **Drag a drink** onto another position to move it, or onto another drink to swap them.
- **Type in the search box** to highlight matches. Press Enter or select a result to select that drink.
- **Escape** cancels editing, moving or removing.

Shelf 1 is the top shelf, and positions are numbered from the left, starting at 1.

## Actions

Every action needs the `config_entry_id` of the cabinet. In the action editor you can pick the cabinet from a list.

| Action | Fields | Result |
| --- | --- | --- |
| `beverage_cellar.add_item` | `name`, `shelf`, `slot`, optional `notes` | Adds a drink to an empty position. Can return `item_id`. |
| `beverage_cellar.update_item` | `item_id`, `name` and/or `notes` | Changes the name or notes. |
| `beverage_cellar.move_item` | `item_id`, `shelf`, `slot`, optional `swap` | Moves a drink. With `swap: true`, a drink already at the target takes the old position; otherwise the move is refused. |
| `beverage_cellar.remove_item` | `item_id` | Removes a drink. |
| `beverage_cellar.search_items` | optional `query` | Returns matching drinks (name or notes, case-insensitive), sorted by position, with the shelf capacities and total capacity. An empty query returns everything. |

Names can be up to 100 characters long and notes up to 1000. Rejected requests, for example a position that is taken or does not exist, give a translated error message that says why.

Example: add a drink and keep its ID.

```yaml
action: beverage_cellar.add_item
data:
  config_entry_id: 01JF8Y0ZQ3V3C9W1M2N4P5R6S7
  name: Sparkling water
  shelf: 1
  slot: 3
  notes: Best before May
response_variable: added
```

Example: find where the juices are.

```yaml
action: beverage_cellar.search_items
data:
  config_entry_id: 01JF8Y0ZQ3V3C9W1M2N4P5R6S7
  query: juice
response_variable: found
```

```yaml
items:
  - id: 2f1c…
    name: Orange juice
    shelf: 1
    slot: 3
    notes: ""
shelf_capacities: [8, 6, 6]
total_capacity: 20
```

## Sensors

Each cabinet is a device with two sensors:

| Sensor | Example entity ID | Value |
| --- | --- | --- |
| Stored items | `sensor.kitchen_cabinet_stored_items` | Occupied positions. |
| Available positions | `sensor.kitchen_cabinet_available_positions` | Free positions. |

They update as soon as the inventory changes, and they record long-term statistics.

## Data

The inventory of each cabinet is stored in `<config>/.storage/beverage_cellar.<entry_id>`. It is included in Home Assistant backups and deleted when you delete the cabinet. Inventories saved by version 0.1.0 load unchanged.

## Development

The card is written in TypeScript in `frontend/src/beverage-cellar-card.ts`. The browser loads `custom_components/beverage_cellar/frontend/beverage-cellar-card.js`, which is generated: don't edit it, build it.

```bash
cd frontend
npm ci
npm run check   # type-check
npm run build   # regenerate the .js
```

Python checks:

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/ruff check custom_components tests
.venv/bin/mypy custom_components/beverage_cellar
.venv/bin/pytest
```

GitHub Actions runs these checks, hassfest and the HACS validation on every push and pull request. It also fails when the built card does not match its TypeScript source.
