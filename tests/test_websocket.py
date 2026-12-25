"""Tests for the Beverage Cellar websocket API."""

from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.beverage_cellar.const import DOMAIN, SERVICE_REMOVE_ITEM

from .const import CABINET_NAME, ENTRY_ID, ITEM_JUICE, ITEM_WATER

SNAPSHOT: dict[str, Any] = {
    "config_entry_id": ENTRY_ID,
    "name": CABINET_NAME,
    "shelf_capacities": [3, 2],
    "total_capacity": 5,
    "items": [ITEM_WATER, ITEM_JUICE],
    "occupied": 2,
    "available": 3,
}


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize(
    "message",
    [
        pytest.param({"config_entry_id": ENTRY_ID}, id="explicit"),
        pytest.param({}, id="only_cabinet"),
    ],
)
async def test_subscribe(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    message: dict[str, str],
) -> None:
    """Test the card receives the cabinet now and after each change."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe", **message})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"] == SNAPSHOT

    await hass.services.async_call(
        DOMAIN,
        SERVICE_REMOVE_ITEM,
        {"config_entry_id": ENTRY_ID, "item_id": "water"},
        blocking=True,
    )
    assert (await client.receive_json())["event"] == SNAPSHOT | {
        "items": [ITEM_JUICE],
        "occupied": 1,
        "available": 4,
    }


async def test_subscribe_closed_on_unload(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    init_integration: MockConfigEntry,
) -> None:
    """Test subscribers are told to subscribe again when the cabinet unloads."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    await client.receive_json()

    await hass.config_entries.async_reload(init_integration.entry_id)
    assert (await client.receive_json())["event"] == {"closed": True}


@pytest.mark.usefixtures("init_integration")
async def test_subscribe_needs_entry_with_several_cabinets(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Test the card must name a cabinet when there are several."""
    other = MockConfigEntry(
        domain=DOMAIN,
        title="Pantry",
        data={"cabinet_name": "Pantry", "total_capacity": 1, "shelf_capacities": [1]},
    )
    other.add_to_hass(hass)
    await hass.config_entries.async_setup(other.entry_id)
    await hass.async_block_till_done()

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    response = await client.receive_json()
    assert response["error"]["code"] == "config_entry_required"
    assert f"{CABINET_NAME} = {ENTRY_ID}" in response["error"]["message"]


@pytest.mark.usefixtures("init_integration")
async def test_subscribe_unknown_cabinet(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    """Test subscribing to an unknown cabinet fails."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/subscribe", "config_entry_id": "unknown"}
    )
    response = await client.receive_json()
    assert response["error"]["code"] == "not_found"
