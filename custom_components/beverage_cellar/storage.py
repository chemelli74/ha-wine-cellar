"""Persistent storage and inventory operations."""

from collections.abc import Callable
from copy import deepcopy
import logging
from typing import Any, TypedDict
from uuid import uuid4

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1


class BeverageItem(TypedDict):
    """A beverage stored in one cabinet position."""

    id: str
    name: str
    shelf: int
    slot: int
    notes: str


class InventoryError(Exception):
    """Inventory operation rejected; translation_key names the reason."""

    def __init__(self, translation_key: str, **placeholders: str) -> None:
        """Initialize the error."""
        super().__init__(translation_key)
        self.translation_key = translation_key
        self.placeholders = placeholders


type BeverageCellarConfigEntry = ConfigEntry[BeverageStore]


def storage_key(entry_id: str) -> str:
    """Return the storage key of a cabinet."""
    return f"{DOMAIN}.{entry_id}"


def _parse_item(raw: Any) -> BeverageItem | None:
    """Return a valid item from stored data, or None if it is malformed."""
    if not isinstance(raw, dict):
        return None
    try:
        return BeverageItem(
            id=str(raw["id"]),
            name=str(raw["name"]),
            shelf=int(raw["shelf"]),
            slot=int(raw["slot"]),
            notes=str(raw.get("notes") or ""),
        )
    except KeyError, TypeError, ValueError:
        return None


def items_outside(
    items: list[BeverageItem], shelf_capacities: list[int]
) -> list[BeverageItem]:
    """Return the items that have no position in the given geometry."""
    return [
        item
        for item in items
        if not 1 <= item["shelf"] <= len(shelf_capacities)
        or not 1 <= item["slot"] <= shelf_capacities[item["shelf"] - 1]
    ]


class BeverageStore:
    """Manage the items stored in one cabinet."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, shelf_capacities: list[int]
    ) -> None:
        """Initialize the store."""
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, storage_key(entry_id)
        )
        self.shelf_capacities = list(shelf_capacities)
        self.items: list[BeverageItem] = []
        self._listeners: list[Callable[[], None]] = []
        self.closed = False

    @property
    def total_capacity(self) -> int:
        """Return the number of positions in the cabinet."""
        return sum(self.shelf_capacities)

    @property
    def occupied(self) -> int:
        """Return the number of occupied positions."""
        return len(self.items)

    @property
    def available(self) -> int:
        """Return the number of free positions."""
        return max(0, self.total_capacity - self.occupied)

    async def async_load(self) -> None:
        """Load the inventory from Home Assistant storage."""
        stored = await self._store.async_load()
        if not stored or not isinstance(stored.get("items"), list):
            return
        for raw in stored["items"]:
            if (item := _parse_item(raw)) is None:
                _LOGGER.warning("Ignoring malformed stored item: %s", raw)
                continue
            self.items.append(item)
        if misplaced := items_outside(self.items, self.shelf_capacities):
            _LOGGER.warning(
                "Stored items outside the configured cabinet geometry: %s",
                ", ".join(item["name"] for item in misplaced),
            )

    def _notify(self) -> None:
        """Notify listeners of a change."""
        for listener in list(self._listeners):
            listener()

    async def _async_save(self) -> None:
        """Persist the inventory and notify listeners."""
        await self._store.async_save({"items": self.items})
        self._notify()

    @callback
    def async_close(self) -> None:
        """Tell listeners this store is unloaded and will not change anymore."""
        self.closed = True
        self._notify()
        self._listeners.clear()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Call listener whenever the inventory changes."""
        self._listeners.append(listener)

        @callback
        def remove_listener() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove_listener

    def snapshot(self) -> dict[str, Any]:
        """Return a detached view of the cabinet."""
        return {
            "shelf_capacities": list(self.shelf_capacities),
            "total_capacity": self.total_capacity,
            "items": self.search(""),
            "occupied": self.occupied,
            "available": self.available,
        }

    def _item_at(self, shelf: int, slot: int) -> BeverageItem | None:
        """Return the item stored at a position."""
        return next(
            (i for i in self.items if i["shelf"] == shelf and i["slot"] == slot),
            None,
        )

    def _validate_position(self, shelf: int, slot: int) -> None:
        """Validate one-based shelf and slot coordinates."""
        if not 1 <= shelf <= len(self.shelf_capacities):
            raise InventoryError(
                "invalid_shelf",
                shelf=str(shelf),
                shelf_count=str(len(self.shelf_capacities)),
            )
        if not 1 <= slot <= self.shelf_capacities[shelf - 1]:
            raise InventoryError(
                "invalid_slot",
                shelf=str(shelf),
                slot=str(slot),
                capacity=str(self.shelf_capacities[shelf - 1]),
            )

    def _validate_free(self, shelf: int, slot: int) -> None:
        """Validate that a position holds no item."""
        if (other := self._item_at(shelf, slot)) is not None:
            raise InventoryError(
                "position_occupied",
                shelf=str(shelf),
                slot=str(slot),
                name=other["name"],
            )

    @staticmethod
    def _clean_name(name: str) -> str:
        """Return a validated item name."""
        if not (clean_name := name.strip()):
            raise InventoryError("empty_name")
        return clean_name

    def _find_item(self, item_id: str) -> BeverageItem:
        """Find an item by ID."""
        for item in self.items:
            if item["id"] == item_id:
                return item
        raise InventoryError("item_not_found", item_id=item_id)

    async def async_add_item(
        self, name: str, shelf: int, slot: int, notes: str = ""
    ) -> str:
        """Add an item to an empty position and return its ID."""
        clean_name = self._clean_name(name)
        self._validate_position(shelf, slot)
        self._validate_free(shelf, slot)
        item_id = str(uuid4())
        self.items.append(
            BeverageItem(
                id=item_id, name=clean_name, shelf=shelf, slot=slot, notes=notes.strip()
            )
        )
        await self._async_save()
        return item_id

    async def async_update_item(
        self, item_id: str, name: str | None = None, notes: str | None = None
    ) -> None:
        """Change the name and/or notes of an item."""
        item = self._find_item(item_id)
        if name is not None:
            item["name"] = self._clean_name(name)
        if notes is not None:
            item["notes"] = notes.strip()
        await self._async_save()

    async def async_move_item(
        self, item_id: str, shelf: int, slot: int, swap: bool = False
    ) -> None:
        """Move an item; with swap, an item at the target takes its old place."""
        item = self._find_item(item_id)
        if item["shelf"] == shelf and item["slot"] == slot:
            return
        self._validate_position(shelf, slot)
        if not swap:
            self._validate_free(shelf, slot)
        elif (other := self._item_at(shelf, slot)) is not None:
            other["shelf"], other["slot"] = item["shelf"], item["slot"]
        item["shelf"], item["slot"] = shelf, slot
        await self._async_save()

    async def async_remove_item(self, item_id: str) -> None:
        """Remove an item from the inventory."""
        self.items.remove(self._find_item(item_id))
        await self._async_save()

    def search(self, query: str) -> list[BeverageItem]:
        """Search item names and notes, case-insensitively, sorted by position."""
        normalized = query.strip().casefold()
        return [
            deepcopy(item)
            for item in sorted(self.items, key=lambda i: (i["shelf"], i["slot"]))
            if not normalized
            or normalized in item["name"].casefold()
            or normalized in item["notes"].casefold()
        ]


async def async_load_items(
    hass: HomeAssistant, entry_id: str, shelf_capacities: list[int]
) -> list[BeverageItem]:
    """Load the items of a cabinet that is not set up."""
    store = BeverageStore(hass, entry_id, shelf_capacities)
    await store.async_load()
    return store.items
