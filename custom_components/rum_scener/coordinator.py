"""Central coordinator for Rum-Scener & Lys-Fade."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import EventStateChangedData, async_track_state_change_event
from homeassistant.helpers.storage import Store

from .const import (
    CONF_ROOM_NAME,
    CONF_ROOMS,
    MODE_FILMLYS,
    MODE_NORMAL,
    MODE_SOVETILSTAND,
    SIGNAL_UPDATE,
    STORAGE_KEY,
    STORAGE_VERSION,
    VALID_MODES,
)
from .models import GlobalConfig, RoomConfig, RoomRuntimeState

_LOGGER = logging.getLogger(__name__)

_INVALID_STATES = {STATE_UNKNOWN, STATE_UNAVAILABLE, "", "none", "None"}
_MEDIA_STOP_STATES = {"idle", "off", "standby"}


class RumScenerCoordinator:
    """Coordinates room scenes (filmlys, sovetilstand) and house-wide light fades."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        merged = {**entry.data, **entry.options}
        self.global_config = GlobalConfig.from_dict(merged)
        self.fade_taend: float = self.global_config.fade_taend
        self.fade_sluk: float = self.global_config.fade_sluk

        raw_rooms = merged.get(CONF_ROOMS)
        if not raw_rooms and merged.get(CONF_ROOM_NAME):
            raw_rooms = [merged]

        self.rooms: dict[str, RoomConfig] = {}
        self.states: dict[str, RoomRuntimeState] = {}
        for raw_room in raw_rooms or []:
            room = RoomConfig.from_dict(raw_room)
            self.rooms[room.room_id] = room
            self.states[room.room_id] = RoomRuntimeState(
                mode=MODE_NORMAL,
                auto_filmlys=room.auto_filmlys,
                film_lysstyrke=room.film_lysstyrke,
                auto_activated=False,
            )

        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{STORAGE_KEY}.{entry.entry_id}"
        )
        self._unsubs: list[Any] = []

    @property
    def signal_name(self) -> str:
        return f"{SIGNAL_UPDATE}_{self.entry.entry_id}"

    async def async_start(self) -> None:
        """Load persisted runtime state and attach state listeners."""
        await self._async_load_state()
        tracked = self._collect_tracked_entities()
        if tracked:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass,
                    sorted(tracked),
                    self._async_handle_state_change,
                )
            )
        self._notify()

    async def async_stop(self) -> None:
        """Unsubscribe all state listeners."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    def _collect_tracked_entities(self) -> set[str]:
        entities: set[str] = set()
        for room in self.rooms.values():
            if room.media_player:
                entities.add(room.media_player)
            entities.update(room.main_lights)
        return entities

    def resolve_room_id(self, room_arg: str | None) -> str | None:
        """Resolve room by ID or display name; defaults to sole room if omitted."""
        if not room_arg:
            if len(self.rooms) == 1:
                return next(iter(self.rooms))
            return None

        cleaned = room_arg.strip()
        if cleaned in self.rooms:
            return cleaned

        lowered = cleaned.lower()
        for room_id, room in self.rooms.items():
            if room_id.lower() == lowered or room.room_name.strip().lower() == lowered:
                return room_id
        return None

    async def async_set_fade_taend(self, value: float) -> None:
        """Update house-wide turn-on transition duration in seconds."""
        self.fade_taend = round(max(0.0, float(value)), 1)
        await self._async_save_state()
        self._notify()

    async def async_set_fade_sluk(self, value: float) -> None:
        """Update house-wide turn-off transition duration in seconds."""
        self.fade_sluk = round(max(0.0, float(value)), 1)
        await self._async_save_state()
        self._notify()

    async def async_set_auto_filmlys(self, room_id: str, enabled: bool) -> None:
        """Enable or disable automatic cinema lighting for a room."""
        state = self._get_state(room_id)
        state.auto_filmlys = bool(enabled)
        await self._async_save_state()
        self._notify()

    async def async_set_film_brightness(self, room_id: str, brightness_pct: int) -> None:
        """Set cinema mode brightness percentage and apply immediately if filmlys is active."""
        room = self._get_room(room_id)
        state = self._get_state(room_id)
        clamped = max(1, min(100, int(round(brightness_pct))))
        state.film_lysstyrke = clamped
        if state.mode == MODE_FILMLYS and room.ambient_lights:
            await self.hass.services.async_call(
                "light",
                "turn_on",
                {
                    "entity_id": list(room.ambient_lights),
                    "brightness_pct": clamped,
                    "transition": self.fade_taend,
                },
                blocking=True,
            )
        await self._async_save_state()
        self._notify()

    async def async_set_mode(
        self,
        room_id: str,
        mode: str,
        *,
        auto_activated: bool = False,
    ) -> None:
        """Transition a room to normal, filmlys, or sovetilstand."""
        if mode not in VALID_MODES:
            raise HomeAssistantError(f"Ugyldig tilstand '{mode}' (brug normal, filmlys eller sovetilstand)")

        room = self._get_room(room_id)
        state = self._get_state(room_id)
        prev_mode = state.mode

        state.mode = mode
        state.auto_activated = auto_activated if mode == MODE_FILMLYS else False

        if mode == MODE_FILMLYS:
            await self._async_apply_filmlys(room, state)
        elif mode == MODE_SOVETILSTAND:
            await self._async_apply_sovetilstand(room)
        else:
            await self._async_apply_normal(room, prev_mode)

        await self._async_save_state()
        self._notify()

    async def async_soft_turn_on(
        self,
        entity_ids: list[str],
        *,
        brightness_pct: int | None = None,
        transition: float | None = None,
    ) -> None:
        """Turn on lights using configured fade-in duration."""
        fade = self.fade_taend if transition is None else max(0.0, float(transition))
        service_data: dict[str, Any] = {
            "entity_id": entity_ids,
            "transition": round(fade, 2),
        }
        if brightness_pct is not None:
            service_data["brightness_pct"] = max(1, min(100, int(brightness_pct)))
        await self.hass.services.async_call("light", "turn_on", service_data, blocking=True)

    async def async_soft_turn_off(
        self,
        entity_ids: list[str],
        *,
        transition: float | None = None,
    ) -> None:
        """Turn off lights using configured fade-out duration."""
        fade = self.fade_sluk if transition is None else max(0.0, float(transition))
        service_data: dict[str, Any] = {
            "entity_id": entity_ids,
            "transition": round(fade, 2),
        }
        await self.hass.services.async_call("light", "turn_off", service_data, blocking=True)

    def _lights_to_turn_off(self, entity_ids: list[str]) -> list[str]:
        result: list[str] = []
        for eid in entity_ids:
            st = self.hass.states.get(eid)
            if st is None or st.state not in (STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN):
                result.append(eid)
        return result

    async def _async_apply_filmlys(self, room: RoomConfig, state: RoomRuntimeState) -> None:
        lights_off = self._lights_to_turn_off(room.main_lights)
        if lights_off:
            await self.hass.services.async_call(
                "light",
                "turn_off",
                {"entity_id": lights_off, "transition": self.fade_sluk},
                blocking=True,
            )

        if room.ambient_lights:
            await self.hass.services.async_call(
                "light",
                "turn_on",
                {
                    "entity_id": list(room.ambient_lights),
                    "brightness_pct": state.film_lysstyrke,
                    "transition": self.fade_taend,
                },
                blocking=True,
            )

        if room.presence_automation:
            await self.hass.services.async_call(
                "automation",
                "turn_off",
                {"entity_id": room.presence_automation},
                blocking=True,
            )

    async def _async_apply_sovetilstand(self, room: RoomConfig) -> None:
        lights_off = self._lights_to_turn_off(room.main_lights)
        if lights_off:
            await self.hass.services.async_call(
                "light",
                "turn_off",
                {"entity_id": lights_off, "transition": self.fade_sluk},
                blocking=True,
            )

        if room.ambient_lights:
            if room.sove_lysstyrke > 0:
                await self.hass.services.async_call(
                    "light",
                    "turn_on",
                    {
                        "entity_id": list(room.ambient_lights),
                        "brightness_pct": room.sove_lysstyrke,
                        "transition": self.fade_taend,
                    },
                    blocking=True,
                )
            else:
                amb_off = self._lights_to_turn_off(room.ambient_lights)
                if amb_off:
                    await self.hass.services.async_call(
                        "light",
                        "turn_off",
                        {"entity_id": amb_off, "transition": self.fade_sluk},
                        blocking=True,
                    )

        if room.presence_automation:
            await self.hass.services.async_call(
                "automation",
                "turn_off",
                {"entity_id": room.presence_automation},
                blocking=True,
            )

    async def _async_apply_normal(self, room: RoomConfig, prev_mode: str) -> None:
        if prev_mode in (MODE_FILMLYS, MODE_SOVETILSTAND) and room.ambient_lights:
            amb_off = self._lights_to_turn_off(room.ambient_lights)
            if amb_off:
                await self.hass.services.async_call(
                    "light",
                    "turn_off",
                    {"entity_id": amb_off, "transition": self.fade_sluk},
                    blocking=True,
                )

        if room.presence_automation:
            await self.hass.services.async_call(
                "automation",
                "turn_on",
                {"entity_id": room.presence_automation},
                blocking=True,
            )

    async def _async_handle_state_change(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data.get("entity_id")
        new_state = event.data.get("new_state")
        old_state = event.data.get("old_state")
        if not entity_id or new_state is None or new_state.state in _INVALID_STATES:
            return

        for room_id, room in self.rooms.items():
            state = self.states[room_id]

            if room.media_player == entity_id and state.auto_filmlys:
                if new_state.state == "playing" and (old_state is None or old_state.state != "playing"):
                    if state.mode == MODE_NORMAL:
                        await self.async_set_mode(room_id, MODE_FILMLYS, auto_activated=True)
                elif (
                    new_state.state in _MEDIA_STOP_STATES
                    and state.mode == MODE_FILMLYS
                    and state.auto_activated
                ):
                    await self.async_set_mode(room_id, MODE_NORMAL)

            if (
                entity_id in room.main_lights
                and state.mode == MODE_SOVETILSTAND
                and new_state.state == STATE_ON
                and (old_state is None or old_state.state != STATE_ON)
            ):
                _LOGGER.debug(
                    "Sovetilstand aktiv i %s: slukker hovedlys %s igen",
                    room.room_name,
                    entity_id,
                )
                await self.hass.services.async_call(
                    "light",
                    "turn_off",
                    {"entity_id": [entity_id], "transition": self.fade_sluk},
                    blocking=True,
                )

    def _get_room(self, room_id: str) -> RoomConfig:
        room = self.rooms.get(room_id)
        if room is None:
            raise HomeAssistantError(f"Ukendt rum '{room_id}'")
        return room

    def _get_state(self, room_id: str) -> RoomRuntimeState:
        state = self.states.get(room_id)
        if state is None:
            raise HomeAssistantError(f"Ukendt rum '{room_id}'")
        return state

    @callback
    def _notify(self) -> None:
        async_dispatcher_send(self.hass, self.signal_name)

    async def _async_load_state(self) -> None:
        stored = await self._store.async_load()
        if not isinstance(stored, dict):
            return

        if (
            "fade_taend" in stored
            and stored.get("config_fade_taend") == self.global_config.fade_taend
        ):
            self.fade_taend = float(stored["fade_taend"])
        if (
            "fade_sluk" in stored
            and stored.get("config_fade_sluk") == self.global_config.fade_sluk
        ):
            self.fade_sluk = float(stored["fade_sluk"])

        stored_rooms = stored.get("rooms", {})
        if not isinstance(stored_rooms, dict):
            return

        for room_id, room_data in stored_rooms.items():
            if room_id not in self.states or not isinstance(room_data, dict):
                continue
            room = self.rooms[room_id]
            state = self.states[room_id]
            mode = room_data.get("mode", MODE_NORMAL)
            if mode in VALID_MODES:
                state.mode = mode
            state.auto_activated = bool(room_data.get("auto_activated", False))
            if (
                "auto_filmlys" in room_data
                and room_data.get("config_auto_filmlys") == room.auto_filmlys
            ):
                state.auto_filmlys = bool(room_data["auto_filmlys"])
            if (
                "film_lysstyrke" in room_data
                and room_data.get("config_film_lysstyrke") == room.film_lysstyrke
            ):
                state.film_lysstyrke = int(room_data["film_lysstyrke"])

    async def _async_save_state(self) -> None:
        payload: dict[str, Any] = {
            "fade_taend": self.fade_taend,
            "fade_sluk": self.fade_sluk,
            "config_fade_taend": self.global_config.fade_taend,
            "config_fade_sluk": self.global_config.fade_sluk,
            "rooms": {
                room_id: {
                    "mode": state.mode,
                    "auto_activated": state.auto_activated,
                    "auto_filmlys": state.auto_filmlys,
                    "film_lysstyrke": state.film_lysstyrke,
                    "config_auto_filmlys": self.rooms[room_id].auto_filmlys,
                    "config_film_lysstyrke": self.rooms[room_id].film_lysstyrke,
                }
                for room_id, state in self.states.items()
            },
        }
        await self._store.async_save(payload)
