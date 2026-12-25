"""Tests for the Beverage Cellar actions."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import probatio
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.beverage_cellar.const import (
    DOMAIN,
    SERVICE_ADD_ITEM,
    SERVICE_MOVE_ITEM,
    SERVICE_REMOVE_ITEM,
    SERVICE_SEARCH_ITEMS,
    SERVICE_UPDATE_ITEM,
)

from .const import AVAILABLE_SENSOR, ENTRY_ID, ITEM_JUICE, ITEM_WATER, STORED_SENSOR

pytestmark = pytest.mark.usefixtures("init_integration")


async def _search(hass: HomeAssistant, query: str = "") -> dict[str, Any]:
    """Return the search response."""
    return await hass.services.async_call(
        DOMAIN,
        SERVICE_SEARCH_ITEMS,
        {"config_entry_id": ENTRY_ID, "query": query},
        blocking=True,
        return_response=True,
    )


async def test_sensors(hass: HomeAssistant) -> None:
    """Test the counters reflect the stored inventory."""
    assert hass.states.get(STORED_SENSOR).state == "2"
    assert hass.states.get(AVAILABLE_SENSOR).state == "3"


async def test_add_item(hass: HomeAssistant) -> None:
    """Test adding an item updates the inventory and the sensors."""
    response = await hass.services.async_call(
        DOMAIN,
        SERVICE_ADD_ITEM,
        {
            "config_entry_id": ENTRY_ID,
            "name": "  Lemonade ",
            "shelf": 1,
            "slot": 3,
            "notes": " Homemade ",
        },
        blocking=True,
        return_response=True,
    )
    item_id = response["item_id"]

    result = await _search(hass, "lemon")
    assert result["items"] == [
        {"id": item_id, "name": "Lemonade", "shelf": 1, "slot": 3, "notes": "Homemade"}
    ]
    assert hass.states.get(STORED_SENSOR).state == "3"
    assert hass.states.get(AVAILABLE_SENSOR).state == "2"


async def test_update_item(hass: HomeAssistant) -> None:
    """Test changing name and notes; omitted fields stay unchanged."""
    await hass.services.async_call(
        DOMAIN,
        SERVICE_UPDATE_ITEM,
        {"config_entry_id": ENTRY_ID, "item_id": "water", "notes": ""},
        blocking=True,
    )
    await hass.services.async_call(
        DOMAIN,
        SERVICE_UPDATE_ITEM,
        {"config_entry_id": ENTRY_ID, "item_id": "juice", "name": "Apple juice"},
        blocking=True,
    )

    assert (await _search(hass))["items"] == [
        {**ITEM_WATER, "notes": ""},
        {**ITEM_JUICE, "name": "Apple juice"},
    ]


@pytest.mark.parametrize(
    ("swap", "target", "expected"),
    [
        pytest.param(
            False,
            (2, 1),
            [ITEM_WATER | {"shelf": 2, "slot": 1}, ITEM_JUICE],
            id="empty_target",
        ),
        pytest.param(
            True,
            (2, 2),
            [
                ITEM_JUICE | {"shelf": 1, "slot": 1},
                ITEM_WATER | {"shelf": 2, "slot": 2},
            ],
            id="swap",
        ),
        pytest.param(True, (1, 1), [ITEM_WATER, ITEM_JUICE], id="same_position"),
    ],
)
async def test_move_item(
    hass: HomeAssistant,
    swap: bool,
    target: tuple[int, int],
    expected: list[dict[str, Any]],
) -> None:
    """Test moving an item."""
    await hass.services.async_call(
        DOMAIN,
        SERVICE_MOVE_ITEM,
        {
            "config_entry_id": ENTRY_ID,
            "item_id": "water",
            "shelf": target[0],
            "slot": target[1],
            "swap": swap,
        },
        blocking=True,
    )
    assert (await _search(hass))["items"] == expected


async def test_remove_item(hass: HomeAssistant) -> None:
    """Test removing an item."""
    await hass.services.async_call(
        DOMAIN,
        SERVICE_REMOVE_ITEM,
        {"config_entry_id": ENTRY_ID, "item_id": "water"},
        blocking=True,
    )
    assert (await _search(hass))["items"] == [ITEM_JUICE]
    assert hass.states.get(STORED_SENSOR).state == "1"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        pytest.param("", [ITEM_WATER, ITEM_JUICE], id="all"),
        pytest.param("ORANGE", [ITEM_JUICE], id="name_case_insensitive"),
        pytest.param("may", [ITEM_WATER], id="notes"),
        pytest.param("cola", [], id="no_match"),
    ],
)
async def test_search_items(
    hass: HomeAssistant, query: str, expected: list[dict[str, Any]]
) -> None:
    """Test searching returns the matches and the cabinet geometry."""
    assert await _search(hass, query) == {
        "items": expected,
        "shelf_capacities": [3, 2],
        "total_capacity": 5,
    }


@pytest.mark.parametrize(
    ("service", "data", "translation_key", "placeholders"),
    [
        pytest.param(
            SERVICE_ADD_ITEM,
            {"name": "Cola", "shelf": 1, "slot": 1},
            "position_occupied",
            {"shelf": "1", "slot": "1", "name": "Sparkling water"},
            id="add_occupied",
        ),
        pytest.param(
            SERVICE_ADD_ITEM,
            {"name": "Cola", "shelf": 3, "slot": 1},
            "invalid_shelf",
            {"shelf": "3", "shelf_count": "2"},
            id="add_invalid_shelf",
        ),
        pytest.param(
            SERVICE_ADD_ITEM,
            {"name": "Cola", "shelf": 2, "slot": 3},
            "invalid_slot",
            {"shelf": "2", "slot": "3", "capacity": "2"},
            id="add_invalid_slot",
        ),
        pytest.param(
            SERVICE_ADD_ITEM,
            {"name": "   ", "shelf": 1, "slot": 2},
            "empty_name",
            {},
            id="add_empty_name",
        ),
        pytest.param(
            SERVICE_UPDATE_ITEM,
            {"item_id": "water", "name": " "},
            "empty_name",
            {},
            id="update_empty_name",
        ),
        pytest.param(
            SERVICE_MOVE_ITEM,
            {"item_id": "water", "shelf": 2, "slot": 2},
            "position_occupied",
            {"shelf": "2", "slot": "2", "name": "Orange juice"},
            id="move_occupied",
        ),
        pytest.param(
            SERVICE_REMOVE_ITEM,
            {"item_id": "missing"},
            "item_not_found",
            {"item_id": "missing"},
            id="remove_missing",
        ),
    ],
)
async def test_service_errors(
    hass: HomeAssistant,
    service: str,
    data: dict[str, Any],
    translation_key: str,
    placeholders: dict[str, str],
) -> None:
    """Test rejected operations raise translated errors and change nothing."""
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, service, {"config_entry_id": ENTRY_ID, **data}, blocking=True
        )
    assert err.value.translation_key == translation_key
    assert err.value.translation_placeholders == placeholders
    assert (await _search(hass))["items"] == [ITEM_WATER, ITEM_JUICE]


async def test_update_item_requires_a_field(hass: HomeAssistant) -> None:
    """Test update_item needs a name or notes."""
    with pytest.raises(probatio.Invalid, match="at least one of"):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_UPDATE_ITEM,
            {"config_entry_id": ENTRY_ID, "item_id": "water"},
            blocking=True,
        )


async def test_unknown_cabinet(hass: HomeAssistant) -> None:
    """Test an unknown config entry is rejected."""
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SEARCH_ITEMS,
            {"config_entry_id": "unknown"},
            blocking=True,
            return_response=True,
        )
    assert err.value.translation_key == "cabinet_not_found"


async def test_unloaded_cabinet(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test an unloaded cabinet is rejected."""
    await hass.config_entries.async_unload(init_integration.entry_id)
    with pytest.raises(ServiceValidationError) as err:
        await _search(hass)
    assert err.value.translation_key == "cabinet_not_loaded"
