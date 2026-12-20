"""Beverage Cellar integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    CONF_CABINET_NAME,
    CONF_SHELF_CAPACITIES,
    DOMAIN,
    PLATFORMS,
    SERVICE_ADD_ITEM,
    SERVICE_MOVE_ITEM,
    SERVICE_REMOVE_ITEM,
    SERVICE_SEARCH_ITEMS,
)
from .storage import BeverageStore

_LOGGER = logging.getLogger(__name__)

type BeverageCellarConfigEntry = ConfigEntry


def _get_runtime(hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
    """Return the runtime data for a configured cabinet."""
    runtime = hass.data.get(DOMAIN, {}).get(entry_id)
    if runtime is None:
        raise HomeAssistantError(f"Unknown Beverage Cellar config entry: {entry_id}")
    return runtime


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register inventory services."""

    async def handle_add_item(call: ServiceCall) -> None:
        runtime = _get_runtime(hass, call.data["config_entry_id"])
        try:
            await runtime["store"].async_add_item(
                call.data["name"],
                call.data["shelf"],
                call.data["slot"],
                call.data.get("notes", ""),
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        runtime["coordinator"].async_set_updated_data(
            runtime["store"].snapshot()
        )

    async def handle_move_item(call: ServiceCall) -> None:
        runtime = _get_runtime(hass, call.data["config_entry_id"])
        try:
            await runtime["store"].async_move_item(
                call.data["item_id"], call.data["shelf"], call.data["slot"]
            )
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        runtime["coordinator"].async_set_updated_data(
            runtime["store"].snapshot()
        )

    async def handle_remove_item(call: ServiceCall) -> None:
        runtime = _get_runtime(hass, call.data["config_entry_id"])
        await runtime["store"].async_remove_item(call.data["item_id"])
        runtime["coordinator"].async_set_updated_data(
            runtime["store"].snapshot()
        )

    async def handle_search_items(call: ServiceCall) -> dict[str, Any]:
        runtime = _get_runtime(hass, call.data["config_entry_id"])
        return {
            "items": runtime["store"].search(call.data.get("query", "")),
        }

    entry_schema = vol.Required("config_entry_id"): cv.string
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_ITEM,
        handle_add_item,
        schema=vol.Schema(
            {
                entry_schema,
                vol.Required("name"): cv.string,
                vol.Required("shelf"): vol.All(vol.Coerce(int), vol.Range(min=1)),
                vol.Required("slot"): vol.All(vol.Coerce(int), vol.Range(min=1)),
                vol.Optional("notes", default=""): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_MOVE_ITEM,
        handle_move_item,
        schema=vol.Schema(
            {
                entry_schema,
                vol.Required("item_id"): cv.string,
                vol.Required("shelf"): vol.All(vol.Coerce(int), vol.Range(min=1)),
                vol.Required("slot"): vol.All(vol.Coerce(int), vol.Range(min=1)),
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_REMOVE_ITEM,
        handle_remove_item,
        schema=vol.Schema(
            {
                entry_schema,
                vol.Required("item_id"): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEARCH_ITEMS,
        handle_search_items,
        schema=vol.Schema(
            {
                entry_schema,
                vol.Optional("query", default=""): cv.string,
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: BeverageCellarConfigEntry
) -> bool:
    """Set up a configured cabinet."""
    store = BeverageStore(
        hass, entry.entry_id, entry.data[CONF_SHELF_CAPACITIES]
    )
    await store.async_load()

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"{DOMAIN}_{entry.entry_id}",
        update_method=lambda: _async_get_snapshot(store),
    )
    await coordinator.async_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "store": store,
        "coordinator": coordinator,
    }
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_get_snapshot(store: BeverageStore) -> dict[str, Any]:
    """Return the current inventory snapshot."""
    return store.snapshot()


async def async_unload_entry(
    hass: HomeAssistant, entry: BeverageCellarConfigEntry
) -> bool:
    """Unload a cabinet."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.data[DOMAIN].pop(entry.entry_id)
    if not hass.data[DOMAIN]:
        hass.data.pop(DOMAIN)
    return True
