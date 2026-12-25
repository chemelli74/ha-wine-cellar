"""Tests for the Beverage Cellar config and options flows."""

from typing import Any

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.beverage_cellar.const import (
    CONF_CABINET_NAME,
    CONF_SHELF_CAPACITIES,
    CONF_SHELF_COUNT,
    CONF_TOTAL_CAPACITY,
    DOMAIN,
)

from .const import CABINET_NAME, SHELF_CAPACITIES

USER_INPUT = {
    CONF_CABINET_NAME: "  Pantry  ",
    CONF_SHELF_COUNT: 3,
    CONF_TOTAL_CAPACITY: 20,
    CONF_SHELF_CAPACITIES: "8, 6,6",
}
OPTIONS_INPUT = {
    CONF_CABINET_NAME: CABINET_NAME,
    CONF_SHELF_COUNT: 3,
    CONF_TOTAL_CAPACITY: 9,
    CONF_SHELF_CAPACITIES: "4,3,2",
}


async def test_user_flow(hass: HomeAssistant) -> None:
    """Test creating a cabinet."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pantry"
    assert result["data"] == {
        CONF_CABINET_NAME: "Pantry",
        CONF_TOTAL_CAPACITY: 20,
        CONF_SHELF_CAPACITIES: [8, 6, 6],
    }
    assert result["result"].unique_id == "pantry"


@pytest.mark.parametrize(
    ("user_input", "errors"),
    [
        pytest.param(
            {CONF_SHELF_CAPACITIES: "8,x,6"},
            {CONF_SHELF_CAPACITIES: "invalid_shelf_capacities"},
            id="not_a_number",
        ),
        pytest.param(
            {CONF_SHELF_CAPACITIES: "8,0,12"},
            {CONF_SHELF_CAPACITIES: "invalid_shelf_capacities"},
            id="zero_capacity",
        ),
        pytest.param(
            {CONF_SHELF_CAPACITIES: "10,10"},
            {CONF_SHELF_CAPACITIES: "shelf_count_mismatch"},
            id="shelf_count",
        ),
        pytest.param(
            {CONF_TOTAL_CAPACITY: 21},
            {CONF_TOTAL_CAPACITY: "capacity_mismatch"},
            id="total",
        ),
        pytest.param(
            {CONF_CABINET_NAME: " - "},
            {CONF_CABINET_NAME: "invalid_name"},
            id="name",
        ),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, user_input: dict[str, Any], errors: dict[str, str]
) -> None:
    """Test validation errors and recovery."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, **user_input}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_already_configured(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test a second cabinet with the same name is refused."""
    mock_config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            **USER_INPUT,
            CONF_CABINET_NAME: "kitchen CABINET",
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test changing the geometry keeps the inventory and reloads the cabinet."""
    result = await hass.config_entries.options.async_init(init_integration.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], OPTIONS_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert init_integration.options == {
        CONF_TOTAL_CAPACITY: 9,
        CONF_SHELF_CAPACITIES: [4, 3, 2],
    }
    assert init_integration.state is ConfigEntryState.LOADED
    assert init_integration.runtime_data.shelf_capacities == [4, 3, 2]
    assert len(init_integration.runtime_data.items) == 2


async def test_options_flow_rename(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test renaming a cabinet updates its title and unique ID."""
    result = await hass.config_entries.options.async_init(init_integration.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {**OPTIONS_INPUT, CONF_CABINET_NAME: "Garage fridge"},
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert init_integration.title == "Garage fridge"
    assert init_integration.unique_id == "garage-fridge"


async def test_options_flow_name_in_use(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test renaming to another cabinet's name is refused."""
    MockConfigEntry(domain=DOMAIN, unique_id="pantry", title="Pantry").add_to_hass(hass)
    result = await hass.config_entries.options.async_init(init_integration.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**OPTIONS_INPUT, CONF_CABINET_NAME: "Pantry"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_CABINET_NAME: "name_in_use"}


@pytest.mark.usefixtures("mock_storage")
@pytest.mark.parametrize(
    "load", [pytest.param(True, id="loaded"), pytest.param(False, id="not_loaded")]
)
async def test_options_flow_items_outside(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, load: bool
) -> None:
    """Test a geometry that would lose an item's position is refused."""
    mock_config_entry.add_to_hass(hass)
    if load:
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            **OPTIONS_INPUT,
            CONF_SHELF_COUNT: 2,
            CONF_TOTAL_CAPACITY: 4,
            CONF_SHELF_CAPACITIES: "3,1",
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "items_outside_geometry"}
    assert result["description_placeholders"] == {"items": "Orange juice (2/2)"}
    assert mock_config_entry.options == {}


async def test_options_flow_prefills_current_geometry(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test the form starts from the configured values."""
    result = await hass.config_entries.options.async_init(init_integration.entry_id)
    schema = result["data_schema"].schema
    defaults = {str(key): key.default() for key in schema}
    assert defaults == {
        CONF_CABINET_NAME: CABINET_NAME,
        CONF_SHELF_COUNT: len(SHELF_CAPACITIES),
        CONF_TOTAL_CAPACITY: sum(SHELF_CAPACITIES),
        CONF_SHELF_CAPACITIES: "3, 2",
    }
