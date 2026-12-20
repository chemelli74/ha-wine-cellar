"""Sensors for Beverage Cellar."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_CABINET_NAME, DOMAIN
from .storage import BeverageStore


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up cabinet sensors."""
    runtime = hass.data[DOMAIN][entry.entry_id]
    coordinator = runtime["coordinator"]
    store: BeverageStore = runtime["store"]
    device_info = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.data[CONF_CABINET_NAME],
        manufacturer="Generic",
        model="Configurable beverage cabinet",
    )
    async_add_entities(
        [
            BeverageCountSensor(coordinator, device_info, entry.entry_id),
            BeverageAvailableSensor(coordinator, device_info, entry.entry_id),
        ]
    )


class BeverageBaseSensor(CoordinatorEntity, SensorEntity):
    """Base class for cabinet inventory sensors."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, device_info: DeviceInfo, entry_id: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_device_info = device_info
        self._entry_id = entry_id


class BeverageCountSensor(BeverageBaseSensor):
    """Number of stored items."""

    _attr_name = "Stored items"
    _attr_icon = "mdi:bottle-soda-outline"
    _attr_native_unit_of_measurement = "items"

    def __init__(self, coordinator, device_info: DeviceInfo, entry_id: str) -> None:
        super().__init__(coordinator, device_info, entry_id)
        self._attr_unique_id = f"{entry_id}_stored_items"

    @property
    def native_value(self) -> int:
        """Return the number of stored items."""
        return self.coordinator.data["occupied"]


class BeverageAvailableSensor(BeverageBaseSensor):
    """Number of available positions."""

    _attr_name = "Available positions"
    _attr_icon = "mdi:archive-check-outline"
    _attr_native_unit_of_measurement = "items"

    def __init__(self, coordinator, device_info: DeviceInfo, entry_id: str) -> None:
        super().__init__(coordinator, device_info, entry_id)
        self._attr_unique_id = f"{entry_id}_available_positions"

    @property
    def native_value(self) -> int:
        """Return the number of free positions."""
        return self.coordinator.data["available"]
