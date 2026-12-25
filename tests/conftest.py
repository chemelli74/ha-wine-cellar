"""Fixtures for the Beverage Cellar tests."""

from copy import deepcopy
from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.beverage_cellar.const import (
    CONF_CABINET_NAME,
    CONF_SHELF_CAPACITIES,
    CONF_TOTAL_CAPACITY,
    DOMAIN,
)

from .const import CABINET_NAME, ENTRY_ID, ITEM_JUICE, ITEM_WATER, SHELF_CAPACITIES


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load the custom integration in every test."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a cabinet with two shelves of 3 and 2 positions."""
    return MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        title=CABINET_NAME,
        unique_id="kitchen-cabinet",
        data={
            CONF_CABINET_NAME: CABINET_NAME,
            CONF_TOTAL_CAPACITY: sum(SHELF_CAPACITIES),
            CONF_SHELF_CAPACITIES: SHELF_CAPACITIES,
        },
    )


@pytest.fixture
def stored_items() -> list[dict[str, Any]]:
    """Return the items stored before the test starts."""
    return [deepcopy(ITEM_WATER), deepcopy(ITEM_JUICE)]


@pytest.fixture
def mock_storage(
    hass_storage: dict[str, Any], stored_items: list[dict[str, Any]]
) -> dict[str, Any]:
    """Store the inventory in the version 1 format."""
    key = f"{DOMAIN}.{ENTRY_ID}"
    hass_storage[key] = {
        "version": 1,
        "minor_version": 1,
        "key": key,
        "data": {"items": stored_items},
    }
    return hass_storage


@pytest.fixture
async def init_integration(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_storage: dict[str, Any],
) -> MockConfigEntry:
    """Set up the integration with a stored inventory."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry
