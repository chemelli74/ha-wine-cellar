"""Constants for the Beverage Cellar integration."""

from typing import Final

DOMAIN: Final = "beverage_cellar"

CONF_CABINET_NAME: Final = "cabinet_name"
CONF_TOTAL_CAPACITY: Final = "total_capacity"
CONF_SHELF_CAPACITIES: Final = "shelf_capacities"

PLATFORMS: Final = ["sensor"]

SERVICE_ADD_ITEM: Final = "add_item"
SERVICE_MOVE_ITEM: Final = "move_item"
SERVICE_REMOVE_ITEM: Final = "remove_item"
SERVICE_SEARCH_ITEMS: Final = "search_items"
