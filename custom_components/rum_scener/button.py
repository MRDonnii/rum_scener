"""Button platform for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MODE_NORMAL
from .coordinator import RumScenerCoordinator
from .entity import RumScenerRoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Rum-Scener button entities."""
    coordinator: RumScenerCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [RoomNormalButton(coordinator, room_id) for room_id in coordinator.rooms]
    )


class RoomNormalButton(RumScenerRoomEntity, ButtonEntity):
    """Button to return a room to normal mode."""

    _attr_icon = "mdi:restore"

    def __init__(self, coordinator: RumScenerCoordinator, room_id: str) -> None:
        super().__init__(coordinator, room_id, "normal", "button")

    async def async_press(self) -> None:
        await self.coordinator.async_set_mode(self.room_id, MODE_NORMAL)
