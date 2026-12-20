"""Sensor platform for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, VALID_MODES
from .coordinator import RumScenerCoordinator
from .entity import RumScenerRoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Rum-Scener sensor entities."""
    coordinator: RumScenerCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [RoomActiveModeSensor(coordinator, room_id) for room_id in coordinator.rooms]
    )


class RoomActiveModeSensor(RumScenerRoomEntity, SensorEntity):
    """Reports the active scene mode (normal, filmlys, sovetilstand) for a room."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(VALID_MODES)
    _attr_icon = "mdi:home-lightbulb-outline"

    def __init__(self, coordinator: RumScenerCoordinator, room_id: str) -> None:
        super().__init__(coordinator, room_id, "aktiv_tilstand", "sensor")

    @property
    def native_value(self) -> str:
        return self.coordinator.states[self.room_id].mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        room = self.coordinator.rooms[self.room_id]
        state = self.coordinator.states[self.room_id]
        return {
            "room_id": room.room_id,
            "room_name": room.room_name,
            "auto_filmlys": state.auto_filmlys,
            "auto_activated": state.auto_activated,
            "film_lysstyrke": state.film_lysstyrke,
            "sove_lysstyrke": room.sove_lysstyrke,
            "main_lights": list(room.main_lights),
            "ambient_lights": list(room.ambient_lights),
            "media_player": room.media_player,
            "presence_automation": room.presence_automation,
            "fade_taend": self.coordinator.fade_taend,
            "fade_sluk": self.coordinator.fade_sluk,
        }
