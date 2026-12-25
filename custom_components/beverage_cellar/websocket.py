"""Websocket API used by the Lovelace card."""

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
import probatio

from .const import DOMAIN
from .services import async_get_loaded_entry


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register the websocket commands."""
    websocket_api.async_register_command(hass, ws_subscribe)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/subscribe",
        probatio.Optional("config_entry_id"): str,
    }
)
@callback
def ws_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the cabinet contents now and after every change."""
    if (entry_id := msg.get("config_entry_id")) is None:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if len(entries) != 1:
            connection.send_error(
                msg["id"],
                "config_entry_required",
                "Set config_entry_id in the card: "
                + ", ".join(f"{e.title} = {e.entry_id}" for e in entries),
            )
            return
        entry_id = entries[0].entry_id

    try:
        entry = async_get_loaded_entry(hass, entry_id)
    except ServiceValidationError as err:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, str(err))
        return
    store = entry.runtime_data

    @callback
    def send_snapshot() -> None:
        # A closed store belongs to an unloaded entry: the card subscribes again.
        payload = (
            {"closed": True}
            if store.closed
            else {"config_entry_id": entry_id, "name": entry.title, **store.snapshot()}
        )
        connection.send_message(websocket_api.event_message(msg["id"], payload))

    connection.subscriptions[msg["id"]] = store.async_add_listener(send_snapshot)
    connection.send_result(msg["id"])
    send_snapshot()
