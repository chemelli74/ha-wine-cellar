"""Sensors for Beverage Cellar."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .storage import BeverageCellarConfigEntry, BeverageStore

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class BeverageSensorEntityDescription(SensorEntityDescription):
    """Describes a cabinet sensor."""

    value_fn: Callable[[BeverageStore], int]


SENSORS: tuple[BeverageSensorEntityDescription, ...] = (
    BeverageSensorEntityDescription(
        key="stored_items",
        translation_key="stored_items",
        native_unit_of_measurement="items",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda store: store.occupied,
    ),
    BeverageSensorEntityDescription(
        key="available_positions",
        translation_key="available_positions",
        native_unit_of_measurement="items",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda store: store.available,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BeverageCellarConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up cabinet sensors."""
    async_add_entities(BeverageSensor(entry, description) for description in SENSORS)


class BeverageSensor(SensorEntity):
    """Inventory counter of a cabinet."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: BeverageSensorEntityDescription

    def __init__(
        self,
        entry: BeverageCellarConfigEntry,
        description: BeverageSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        self.entity_description = description
        self._store = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Generic",
            model="Configurable beverage cabinet",
        )

    async def async_added_to_hass(self) -> None:
        """Follow inventory changes."""
        self.async_on_remove(self._store.async_add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> int:
        """Return the counter."""
        return self.entity_description.value_fn(self._store)
