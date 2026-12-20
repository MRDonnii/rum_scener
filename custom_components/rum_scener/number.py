"""Number platform for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import RumScenerCoordinator
from .entity import RumScenerGlobalEntity, RumScenerRoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Rum-Scener number entities."""
    coordinator: RumScenerCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[NumberEntity] = [
        GlobalFadeTaendNumber(coordinator),
        GlobalFadeSlukNumber(coordinator),
    ]
    for room_id in coordinator.rooms:
        entities.append(RoomFilmBrightnessNumber(coordinator, room_id))
    async_add_entities(entities)


class GlobalFadeTaendNumber(RumScenerGlobalEntity, NumberEntity):
    """House-wide default fade-in transition duration in seconds."""

    _attr_icon = "mdi:lightbulb-on-outline"
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = 0.0
    _attr_native_max_value = 10.0
    _attr_native_step = 0.1
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS

    def __init__(self, coordinator: RumScenerCoordinator) -> None:
        super().__init__(coordinator, "fade_taend", "number")

    @property
    def native_value(self) -> float:
        return self.coordinator.fade_taend

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_fade_taend(value)


class GlobalFadeSlukNumber(RumScenerGlobalEntity, NumberEntity):
    """House-wide default fade-out transition duration in seconds."""

    _attr_icon = "mdi:lightbulb-off-outline"
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = 0.0
    _attr_native_max_value = 15.0
    _attr_native_step = 0.1
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS

    def __init__(self, coordinator: RumScenerCoordinator) -> None:
        super().__init__(coordinator, "fade_sluk", "number")

    @property
    def native_value(self) -> float:
        return self.coordinator.fade_sluk

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_fade_sluk(value)


class RoomFilmBrightnessNumber(RumScenerRoomEntity, NumberEntity):
    """Cinema lighting brightness percentage for a room."""

    _attr_icon = "mdi:brightness-6"
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = 1.0
    _attr_native_max_value = 100.0
    _attr_native_step = 1.0
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, coordinator: RumScenerCoordinator, room_id: str) -> None:
        super().__init__(coordinator, room_id, "film_lysstyrke", "number")

    @property
    def native_value(self) -> float:
        return float(self.coordinator.states[self.room_id].film_lysstyrke)

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_film_brightness(self.room_id, int(round(value)))
