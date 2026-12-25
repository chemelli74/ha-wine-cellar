"""Config flow for Beverage Cellar."""

import re
from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
)
import probatio

from .const import (
    CONF_CABINET_NAME,
    CONF_SHELF_CAPACITIES,
    CONF_SHELF_COUNT,
    CONF_TOTAL_CAPACITY,
    DOMAIN,
    MAX_SHELF_CAPACITY,
    MAX_SHELVES,
    MAX_TOTAL_CAPACITY,
)
from .storage import (
    BeverageCellarConfigEntry,
    BeverageItem,
    async_load_items,
    items_outside,
)

DEFAULT_NAME = "My beverage cabinet"
DEFAULT_SHELF_CAPACITIES = [8, 8, 8]


class InvalidCapacitiesError(ValueError):
    """Shelf capacities could not be parsed."""


def _unique_id(name: str) -> str:
    """Return the unique ID derived from a cabinet name."""
    return re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")


def _parse_shelf_capacities(value: str) -> list[int]:
    """Parse comma-separated shelf capacities."""
    try:
        capacities = [int(part) for part in value.split(",") if part.strip()]
    except ValueError as err:
        raise InvalidCapacitiesError from err
    if not capacities or not all(1 <= c <= MAX_SHELF_CAPACITY for c in capacities):
        raise InvalidCapacitiesError
    return capacities


def _schema(name: str, capacities: list[int]) -> probatio.Schema:
    """Return the cabinet form, prefilled with the given values."""
    return probatio.Schema(
        {
            probatio.Required(CONF_CABINET_NAME, default=name): TextSelector(),
            probatio.Required(
                CONF_SHELF_COUNT, default=len(capacities)
            ): NumberSelector(
                NumberSelectorConfig(
                    min=1, max=MAX_SHELVES, step=1, mode=NumberSelectorMode.BOX
                )
            ),
            probatio.Required(
                CONF_TOTAL_CAPACITY, default=sum(capacities)
            ): NumberSelector(
                NumberSelectorConfig(
                    min=1, max=MAX_TOTAL_CAPACITY, step=1, mode=NumberSelectorMode.BOX
                )
            ),
            probatio.Required(
                CONF_SHELF_CAPACITIES, default=", ".join(map(str, capacities))
            ): TextSelector(),
        }
    )


def _validate(user_input: dict[str, Any]) -> tuple[str, list[int], dict[str, str]]:
    """Validate the form; return name, capacities and errors."""
    errors: dict[str, str] = {}
    name = user_input[CONF_CABINET_NAME].strip()
    capacities: list[int] = []
    if not _unique_id(name):
        errors[CONF_CABINET_NAME] = "invalid_name"
    try:
        capacities = _parse_shelf_capacities(user_input[CONF_SHELF_CAPACITIES])
    except InvalidCapacitiesError:
        errors[CONF_SHELF_CAPACITIES] = "invalid_shelf_capacities"
    else:
        if len(capacities) != int(user_input[CONF_SHELF_COUNT]):
            errors[CONF_SHELF_CAPACITIES] = "shelf_count_mismatch"
        elif sum(capacities) != int(user_input[CONF_TOTAL_CAPACITY]):
            errors[CONF_TOTAL_CAPACITY] = "capacity_mismatch"
    return name, capacities, errors


class BeverageCellarConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Beverage Cellar."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure a cabinet."""
        errors: dict[str, str] = {}
        name, capacities = DEFAULT_NAME, DEFAULT_SHELF_CAPACITIES
        if user_input is not None:
            name, capacities, errors = _validate(user_input)
            if not errors:
                await self.async_set_unique_id(_unique_id(name))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_CABINET_NAME: name,
                        CONF_TOTAL_CAPACITY: sum(capacities),
                        CONF_SHELF_CAPACITIES: capacities,
                    },
                )
            capacities = capacities or DEFAULT_SHELF_CAPACITIES

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                _schema(name, capacities), user_input
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return BeverageCellarOptionsFlow()


class BeverageCellarOptionsFlow(OptionsFlow):
    """Change the name and geometry of an existing cabinet."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit the cabinet."""
        entry: BeverageCellarConfigEntry = self.config_entry
        current = list(
            entry.options.get(CONF_SHELF_CAPACITIES, entry.data[CONF_SHELF_CAPACITIES])
        )
        errors: dict[str, str] = {}
        placeholders = {"items": ""}

        if user_input is not None:
            name, capacities, errors = _validate(user_input)
            unique_id = _unique_id(name)
            if not errors and any(
                other.unique_id == unique_id and other.entry_id != entry.entry_id
                for other in self.hass.config_entries.async_entries(DOMAIN)
            ):
                errors[CONF_CABINET_NAME] = "name_in_use"
            if not errors and (
                misplaced := items_outside(
                    await self._async_items(entry, current), capacities
                )
            ):
                errors["base"] = "items_outside_geometry"
                placeholders["items"] = ", ".join(
                    f"{item['name']} ({item['shelf']}/{item['slot']})"
                    for item in misplaced
                )
            if not errors:
                if name != entry.title:
                    self.hass.config_entries.async_update_entry(
                        entry, title=name, unique_id=unique_id
                    )
                return self.async_create_entry(
                    data={
                        CONF_TOTAL_CAPACITY: sum(capacities),
                        CONF_SHELF_CAPACITIES: capacities,
                    }
                )

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _schema(entry.title, current), user_input
            ),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def _async_items(
        self, entry: BeverageCellarConfigEntry, capacities: list[int]
    ) -> list[BeverageItem]:
        """Return the stored items, whether or not the cabinet is loaded."""
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data.items
        return await async_load_items(self.hass, entry.entry_id, capacities)
