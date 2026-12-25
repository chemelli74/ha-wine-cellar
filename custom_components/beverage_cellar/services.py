"""Inventory actions for Beverage Cellar."""

from collections.abc import Awaitable
from typing import cast

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util.json import JsonValueType
import probatio

from .const import (
    ATTR_CONFIG_ENTRY_ID,
    ATTR_ITEM_ID,
    ATTR_NAME,
    ATTR_NOTES,
    ATTR_QUERY,
    ATTR_SHELF,
    ATTR_SLOT,
    ATTR_SWAP,
    DOMAIN,
    MAX_NAME_LENGTH,
    MAX_NOTES_LENGTH,
    SERVICE_ADD_ITEM,
    SERVICE_MOVE_ITEM,
    SERVICE_REMOVE_ITEM,
    SERVICE_SEARCH_ITEMS,
    SERVICE_UPDATE_ITEM,
)
from .storage import BeverageCellarConfigEntry, BeverageStore, InventoryError

POSITION = probatio.All(probatio.Coerce(int), probatio.Range(min=1))
NAME = probatio.All(cv.string, probatio.Length(max=MAX_NAME_LENGTH))
NOTES = probatio.All(cv.string, probatio.Length(max=MAX_NOTES_LENGTH))

ENTRY_SCHEMA = {probatio.Required(ATTR_CONFIG_ENTRY_ID): cv.string}

ADD_ITEM_SCHEMA = probatio.Schema(
    {
        **ENTRY_SCHEMA,
        probatio.Required(ATTR_NAME): NAME,
        probatio.Required(ATTR_SHELF): POSITION,
        probatio.Required(ATTR_SLOT): POSITION,
        probatio.Optional(ATTR_NOTES, default=""): NOTES,
    }
)
UPDATE_ITEM_SCHEMA = probatio.All(
    probatio.Schema(
        {
            **ENTRY_SCHEMA,
            probatio.Required(ATTR_ITEM_ID): cv.string,
            probatio.Optional(ATTR_NAME): NAME,
            probatio.Optional(ATTR_NOTES): NOTES,
        }
    ),
    cv.has_at_least_one_key(ATTR_NAME, ATTR_NOTES),
)
MOVE_ITEM_SCHEMA = probatio.Schema(
    {
        **ENTRY_SCHEMA,
        probatio.Required(ATTR_ITEM_ID): cv.string,
        probatio.Required(ATTR_SHELF): POSITION,
        probatio.Required(ATTR_SLOT): POSITION,
        probatio.Optional(ATTR_SWAP, default=False): cv.boolean,
    }
)
REMOVE_ITEM_SCHEMA = probatio.Schema(
    {**ENTRY_SCHEMA, probatio.Required(ATTR_ITEM_ID): cv.string}
)
SEARCH_ITEMS_SCHEMA = probatio.Schema(
    {**ENTRY_SCHEMA, probatio.Optional(ATTR_QUERY, default=""): cv.string}
)


@callback
def async_get_loaded_entry(
    hass: HomeAssistant, entry_id: str
) -> BeverageCellarConfigEntry:
    """Return a loaded cabinet config entry."""
    entry: BeverageCellarConfigEntry | None = hass.config_entries.async_get_entry(
        entry_id
    )
    if entry is None or entry.domain != DOMAIN:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="cabinet_not_found",
            translation_placeholders={"entry_id": entry_id},
        )
    if entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="cabinet_not_loaded",
            translation_placeholders={"name": entry.title},
        )
    return entry


@callback
def async_get_store(hass: HomeAssistant, entry_id: str) -> BeverageStore:
    """Return the inventory of a loaded cabinet."""
    return async_get_loaded_entry(hass, entry_id).runtime_data


async def _async_run[T](operation: Awaitable[T]) -> T:
    """Run an inventory operation, translating rejections."""
    try:
        return await operation
    except InventoryError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key=err.translation_key,
            translation_placeholders=err.placeholders,
        ) from err


async def _async_add_item(call: ServiceCall) -> ServiceResponse:
    """Add an item to an empty position."""
    store = async_get_store(call.hass, call.data[ATTR_CONFIG_ENTRY_ID])
    item_id = await _async_run(
        store.async_add_item(
            call.data[ATTR_NAME],
            call.data[ATTR_SHELF],
            call.data[ATTR_SLOT],
            call.data[ATTR_NOTES],
        )
    )
    return {ATTR_ITEM_ID: item_id} if call.return_response else None


async def _async_update_item(call: ServiceCall) -> None:
    """Change the name or notes of an item."""
    store = async_get_store(call.hass, call.data[ATTR_CONFIG_ENTRY_ID])
    await _async_run(
        store.async_update_item(
            call.data[ATTR_ITEM_ID],
            name=call.data.get(ATTR_NAME),
            notes=call.data.get(ATTR_NOTES),
        )
    )


async def _async_move_item(call: ServiceCall) -> None:
    """Move an item to another position."""
    store = async_get_store(call.hass, call.data[ATTR_CONFIG_ENTRY_ID])
    await _async_run(
        store.async_move_item(
            call.data[ATTR_ITEM_ID],
            call.data[ATTR_SHELF],
            call.data[ATTR_SLOT],
            swap=call.data[ATTR_SWAP],
        )
    )


async def _async_remove_item(call: ServiceCall) -> None:
    """Remove an item."""
    store = async_get_store(call.hass, call.data[ATTR_CONFIG_ENTRY_ID])
    await _async_run(store.async_remove_item(call.data[ATTR_ITEM_ID]))


async def _async_search_items(call: ServiceCall) -> ServiceResponse:
    """Return the items matching a query and the cabinet geometry."""
    store = async_get_store(call.hass, call.data[ATTR_CONFIG_ENTRY_ID])
    return {
        "items": cast(list[JsonValueType], store.search(call.data[ATTR_QUERY])),
        "shelf_capacities": list(store.shelf_capacities),
        "total_capacity": store.total_capacity,
    }


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the inventory actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_ITEM,
        _async_add_item,
        schema=ADD_ITEM_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_UPDATE_ITEM, _async_update_item, schema=UPDATE_ITEM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_MOVE_ITEM, _async_move_item, schema=MOVE_ITEM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_REMOVE_ITEM, _async_remove_item, schema=REMOVE_ITEM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEARCH_ITEMS,
        _async_search_items,
        schema=SEARCH_ITEMS_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
