"""Config flow for Beverage Cellar."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback

from .const import CONF_CABINET_NAME, CONF_SHELF_CAPACITIES, CONF_TOTAL_CAPACITY, DOMAIN


def _parse_shelf_capacities(value: str) -> list[int]:
    """Parse comma-separated shelf capacities."""
    try:
        capacities = [int(part.strip()) for part in value.split(",")]
    except ValueError as err:
        raise ValueError("invalid_shelf_capacities") from err

    if not capacities or any(capacity < 1 or capacity > 500 for capacity in capacities):
        raise ValueError("invalid_shelf_capacities")
    return capacities


class BeverageCellarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Beverage Cellar."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Configure a cabinet."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                capacities = _parse_shelf_capacities(
                    user_input[CONF_SHELF_CAPACITIES]
                )
            except ValueError:
                errors[CONF_SHELF_CAPACITIES] = "invalid_shelf_capacities"
            else:
                if len(capacities) != user_input["shelf_count"]:
                    errors[CONF_SHELF_CAPACITIES] = "shelf_count_mismatch"
                elif sum(capacities) != user_input[CONF_TOTAL_CAPACITY]:
                    errors[CONF_TOTAL_CAPACITY] = "capacity_mismatch"
                else:
                    cabinet_name = user_input[CONF_CABINET_NAME].strip()
                    unique_id = re.sub(r"[^a-z0-9]+", "-", cabinet_name.casefold()).strip("-")
                    await self.async_set_unique_id(unique_id)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=cabinet_name,
                        data={
                            CONF_CABINET_NAME: cabinet_name,
                            CONF_TOTAL_CAPACITY: user_input[CONF_TOTAL_CAPACITY],
                            CONF_SHELF_CAPACITIES: capacities,
                        },
                    )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_CABINET_NAME, default="My beverage cabinet"): str,
                vol.Required("shelf_count", default=3): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=30)
                ),
                vol.Required(CONF_TOTAL_CAPACITY, default=24): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=500)
                ),
                vol.Required(CONF_SHELF_CAPACITIES, default="8,8,8"): str,
            }
        )

        return self.async_show_form(
            step_id="user", data_schema=data_schema, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Return the options flow."""
        return BeverageCellarOptionsFlow()


class BeverageCellarOptionsFlow(config_entries.OptionsFlow):
    """Handle options for an existing cabinet."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Keep cabinet geometry immutable in the initial release."""
        return self.async_abort(reason="not_supported")
