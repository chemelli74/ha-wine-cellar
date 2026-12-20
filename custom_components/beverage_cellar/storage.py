"""Persistent storage and inventory operations."""

from __future__ import annotations

from copy import deepcopy
from typing import Any
from uuid import uuid4

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store


class BeverageStore:
    """Manage a cabinet layout and its stored items."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, shelf_capacities: list[int]
    ) -> None:
        """Initialize the store."""
        self._store = Store(hass, 1, f"beverage_cellar.{entry_id}")
        self.shelf_capacities = list(shelf_capacities)
        self.items: list[dict[str, Any]] = []

    async def async_load(self) -> None:
        """Load the inventory from Home Assistant storage."""
        stored = await self._store.async_load()
        if stored and isinstance(stored.get("items"), list):
            self.items = stored["items"]

    async def async_save(self) -> None:
        """Persist the inventory."""
        await self._store.async_save({"items": self.items})

    async def async_snapshot(self) -> dict[str, Any]:
        """Return the current cabinet snapshot for the coordinator."""
        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        """Return a detached view of the cabinet."""
        return {
            "shelf_capacities": list(self.shelf_capacities),
            "total_capacity": sum(self.shelf_capacities),
            "items": deepcopy(self.items),
            "occupied": len(self.items),
            "available": sum(self.shelf_capacities) - len(self.items),
        }

    def _validate_position(self, shelf: int, slot: int) -> None:
        """Validate one-based shelf and slot coordinates."""
        if shelf < 1 or shelf > len(self.shelf_capacities):
            raise ValueError("invalid_shelf")
        if slot < 1 or slot > self.shelf_capacities[shelf - 1]:
            raise ValueError("invalid_slot")
        if any(
            item["shelf"] == shelf and item["slot"] == slot
            for item in self.items
        ):
            raise ValueError("position_occupied")

    async def async_add_item(
        self, name: str, shelf: int, slot: int, notes: str = ""
    ) -> str:
        """Add an item to an empty position and return its ID."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("empty_name")
        self._validate_position(shelf, slot)
        item_id = str(uuid4())
        self.items.append(
            {
                "id": item_id,
                "name": clean_name,
                "shelf": shelf,
                "slot": slot,
                "notes": notes.strip(),
            }
        )
        await self.async_save()
        return item_id

    async def async_move_item(self, item_id: str, shelf: int, slot: int) -> None:
        """Move an item to an empty position."""
        item = self._find_item(item_id)
        if item["shelf"] == shelf and item["slot"] == slot:
            return
        self._validate_position(shelf, slot)
        item["shelf"] = shelf
        item["slot"] = slot
        await self.async_save()

    async def async_remove_item(self, item_id: str) -> None:
        """Remove an item from the inventory."""
        if not any(item["id"] == item_id for item in self.items):
            raise ValueError("item_not_found")
        self.items = [item for item in self.items if item["id"] != item_id]
        await self.async_save()

    def search(self, query: str) -> list[dict[str, Any]]:
        """Search item names and notes, case-insensitively."""
        normalized = query.strip().casefold()
        if not normalized:
            return self.snapshot()["items"]
        return [
            deepcopy(item)
            for item in self.items
            if normalized in item["name"].casefold()
            or normalized in item.get("notes", "").casefold()
        ]

    def _find_item(self, item_id: str) -> dict[str, Any]:
        """Find an item by ID."""
        for item in self.items:
            if item["id"] == item_id:
                return item
        raise ValueError("item_not_found")
