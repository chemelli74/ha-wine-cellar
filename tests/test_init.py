"""Tests for the Beverage Cellar setup."""

from typing import Any

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.beverage_cellar.const import (
    CONF_SHELF_CAPACITIES,
    CONF_TOTAL_CAPACITY,
    DOMAIN,
)

from .const import ENTRY_ID, ITEM_JUICE, ITEM_WATER, STORED_SENSOR

STORAGE_KEY = f"{DOMAIN}.{ENTRY_ID}"


async def test_setup_and_unload(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test a cabinet loads its stored inventory and unloads."""
    assert init_integration.state is ConfigEntryState.LOADED
    assert init_integration.runtime_data.items == [ITEM_WATER, ITEM_JUICE]

    await hass.config_entries.async_unload(init_integration.entry_id)
    assert init_integration.state is ConfigEntryState.NOT_LOADED


async def test_remove_entry_deletes_inventory(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    """Test removing a cabinet deletes its stored inventory."""
    assert STORAGE_KEY in hass_storage
    await hass.config_entries.async_remove(init_integration.entry_id)
    await hass.async_block_till_done()
    assert STORAGE_KEY not in hass_storage


@pytest.mark.usefixtures("init_integration")
async def test_card_is_served(
    hass: HomeAssistant, hass_client: ClientSessionGenerator
) -> None:
    """Test the Lovelace card is registered and served."""
    urls = [
        url
        for url in hass.data[DATA_EXTRA_MODULE_URL].urls
        if url.startswith("/beverage_cellar/")
    ]
    assert urls == ["/beverage_cellar/beverage-cellar-card.js?v=0.2.0"]

    client = await hass_client()
    response = await client.get("/beverage_cellar/beverage-cellar-card.js")
    assert response.status == 200
    assert 'const CARD_TAG = "beverage-cellar-card";' in await response.text()


@pytest.mark.parametrize(
    "stored_items",
    [
        [
            {"id": "old", "name": "Iced tea", "shelf": 1, "slot": 2},
            {"name": "No ID", "shelf": 1, "slot": 3},
            {"id": "bad", "name": "Bad shelf", "shelf": "top", "slot": 1},
            "not an item",
        ]
    ],
)
@pytest.mark.usefixtures("mock_storage")
async def test_stored_data_compatibility(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test version 1 items load, missing notes default and malformed are skipped."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.runtime_data.items == [
        {"id": "old", "name": "Iced tea", "shelf": 1, "slot": 2, "notes": ""}
    ]
    assert caplog.text.count("Ignoring malformed stored item") == 3
    assert hass.states.get(STORED_SENSOR).state == "1"


@pytest.mark.usefixtures("mock_storage")
async def test_items_outside_geometry_are_kept(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test items outside a smaller geometry are kept and reported."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={CONF_TOTAL_CAPACITY: 4, CONF_SHELF_CAPACITIES: [3, 1]},
    )
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert len(mock_config_entry.runtime_data.items) == 2
    assert "outside the configured cabinet geometry: Orange juice" in caplog.text
