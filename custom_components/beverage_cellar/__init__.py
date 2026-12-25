"""Beverage Cellar integration."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CARD_FILENAME,
    CARD_URL_BASE,
    CONF_SHELF_CAPACITIES,
    DOMAIN,
    PLATFORMS,
)
from .services import async_setup_services
from .storage import (
    STORAGE_VERSION,
    BeverageCellarConfigEntry,
    BeverageStore,
    storage_key,
)
from .websocket import async_setup_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def get_shelf_capacities(entry: ConfigEntry) -> list[int]:
    """Return the current shelf capacities, top shelf first."""
    return list(
        entry.options.get(CONF_SHELF_CAPACITIES, entry.data[CONF_SHELF_CAPACITIES])
    )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register services, websocket commands and the Lovelace card."""
    async_setup_services(hass)
    async_setup_websocket(hass)

    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                CARD_URL_BASE,
                str(Path(__file__).parent / "frontend"),
                cache_headers=True,
            )
        ]
    )
    add_extra_js_url(hass, f"{CARD_URL_BASE}/{CARD_FILENAME}?v={integration.version}")
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: BeverageCellarConfigEntry
) -> bool:
    """Set up a configured cabinet."""
    store = BeverageStore(hass, entry.entry_id, get_shelf_capacities(entry))
    await store.async_load()
    entry.runtime_data = store
    entry.async_on_unload(store.async_close)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: BeverageCellarConfigEntry
) -> None:
    """Reload the cabinet after its geometry changed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: BeverageCellarConfigEntry
) -> bool:
    """Unload a cabinet."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant, entry: BeverageCellarConfigEntry
) -> None:
    """Delete the inventory of a removed cabinet."""
    await Store(hass, STORAGE_VERSION, storage_key(entry.entry_id)).async_remove()
