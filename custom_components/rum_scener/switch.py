"""Switch platform for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MODE_FILMLYS, MODE_NORMAL, MODE_SOVETILSTAND
from .coordinator import RumScenerCoordinator
from .entity import RumScenerRoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Rum-Scener switch entities."""
    coordinator: RumScenerCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = []
    for room_id in coordinator.rooms:
        entities.append(RoomFilmlysSwitch(coordinator, room_id))
        entities.append(RoomSovetilstandSwitch(coordinator, room_id))
        entities.append(RoomAutoFilmlysSwitch(coordinator, room_id))
    async_add_entities(entities)


class RoomFilmlysSwitch(RumScenerRoomEntity, SwitchEntity):
    """Switch to activate or deactivate cinema lighting for a room."""

    _attr_icon = "mdi:movie-open-play"

    def __init__(self, coordinator: RumScenerCoordinator, room_id: str) -> None:
        super().__init__(coordinator, room_id, "filmlys", "switch")

    @property
    def is_on(self) -> bool:
        return self.coordinator.states[self.room_id].mode == MODE_FILMLYS

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_mode(self.room_id, MODE_FILMLYS)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.states[self.room_id].mode == MODE_FILMLYS:
            await self.coordinator.async_set_mode(self.room_id, MODE_NORMAL)


class RoomSovetilstandSwitch(RumScenerRoomEntity, SwitchEntity):
    """Switch to activate or deactivate sleep mode for a room."""

    _attr_icon = "mdi:weather-night"

    def __init__(self, coordinator: RumScenerCoordinator, room_id: str) -> None:
        super().__init__(coordinator, room_id, "sovetilstand", "switch")

    @property
    def is_on(self) -> bool:
        return self.coordinator.states[self.room_id].mode == MODE_SOVETILSTAND

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_mode(self.room_id, MODE_SOVETILSTAND)

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self.coordinator.states[self.room_id].mode == MODE_SOVETILSTAND:
            await self.coordinator.async_set_mode(self.room_id, MODE_NORMAL)


class RoomAutoFilmlysSwitch(RumScenerRoomEntity, SwitchEntity):
    """Switch to toggle automatic cinema lighting when the room TV starts playing."""

    _attr_icon = "mdi:television-play"

    def __init__(self, coordinator: RumScenerCoordinator, room_id: str) -> None:
        super().__init__(coordinator, room_id, "auto_filmlys", "switch")

    @property
    def is_on(self) -> bool:
        return self.coordinator.states[self.room_id].auto_filmlys

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_auto_filmlys(self.room_id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_auto_filmlys(self.room_id, False)
