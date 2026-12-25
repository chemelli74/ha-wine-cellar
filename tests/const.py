"""Constants for the Beverage Cellar tests."""

from typing import Any

ENTRY_ID = "cabinet_entry"
CABINET_NAME = "Kitchen cabinet"
SHELF_CAPACITIES = [3, 2]

ITEM_WATER: dict[str, Any] = {
    "id": "water",
    "name": "Sparkling water",
    "shelf": 1,
    "slot": 1,
    "notes": "Best before May",
}
ITEM_JUICE: dict[str, Any] = {
    "id": "juice",
    "name": "Orange juice",
    "shelf": 2,
    "slot": 2,
    "notes": "",
}

STORED_SENSOR = "sensor.kitchen_cabinet_stored_items"
AVAILABLE_SENSOR = "sensor.kitchen_cabinet_available_positions"
