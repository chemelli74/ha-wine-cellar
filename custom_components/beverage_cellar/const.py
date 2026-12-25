"""Constants for the Beverage Cellar integration."""

from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "beverage_cellar"

CONF_CABINET_NAME: Final = "cabinet_name"
CONF_SHELF_COUNT: Final = "shelf_count"
CONF_TOTAL_CAPACITY: Final = "total_capacity"
CONF_SHELF_CAPACITIES: Final = "shelf_capacities"

MAX_SHELVES: Final = 30
MAX_SHELF_CAPACITY: Final = 500
MAX_TOTAL_CAPACITY: Final = 500
MAX_NAME_LENGTH: Final = 100
MAX_NOTES_LENGTH: Final = 1000

PLATFORMS: Final = [Platform.SENSOR]

ATTR_CONFIG_ENTRY_ID: Final = "config_entry_id"
ATTR_ITEM_ID: Final = "item_id"
ATTR_NAME: Final = "name"
ATTR_NOTES: Final = "notes"
ATTR_QUERY: Final = "query"
ATTR_SHELF: Final = "shelf"
ATTR_SLOT: Final = "slot"
ATTR_SWAP: Final = "swap"

SERVICE_ADD_ITEM: Final = "add_item"
SERVICE_UPDATE_ITEM: Final = "update_item"
SERVICE_MOVE_ITEM: Final = "move_item"
SERVICE_REMOVE_ITEM: Final = "remove_item"
SERVICE_SEARCH_ITEMS: Final = "search_items"

CARD_FILENAME: Final = "beverage-cellar-card.js"
CARD_URL_BASE: Final = f"/{DOMAIN}"
