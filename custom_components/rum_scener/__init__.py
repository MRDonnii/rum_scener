"""The Rum-Scener & Lys-Fade integration."""

from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    PLATFORMS,
    SERVICE_SET_MODE,
    SERVICE_SOFT_TURN_OFF,
    SERVICE_SOFT_TURN_ON,
    VALID_MODES,
)
from .coordinator import RumScenerCoordinator

_LOGGER = logging.getLogger(__name__)

SOFT_TURN_ON_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Optional("brightness_pct"): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        vol.Optional("transition"): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=60.0)),
    }
)

SOFT_TURN_OFF_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_ids,
        vol.Optional("transition"): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=60.0)),
    }
)

SET_MODE_SCHEMA = vol.Schema(
    {
        vol.Required("mode"): vol.In(VALID_MODES),
        vol.Optional("room"): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Rum-Scener & Lys-Fade from a config entry."""
    coordinator = RumScenerCoordinator(hass, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await coordinator.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    _async_register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    coordinator: RumScenerCoordinator | None = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if coordinator is not None:
        await coordinator.async_stop()

    if not hass.data.get(DOMAIN):
        hass.data.pop(DOMAIN, None)
        for svc in (SERVICE_SOFT_TURN_ON, SERVICE_SOFT_TURN_OFF, SERVICE_SET_MODE):
            if hass.services.has_service(DOMAIN, svc):
                hass.services.async_remove(DOMAIN, svc)

    return unload_ok


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


def _get_coordinators(hass: HomeAssistant) -> list[RumScenerCoordinator]:
    return list(hass.data.get(DOMAIN, {}).values())


def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_SOFT_TURN_ON):
        return

    async def handle_soft_turn_on(call: ServiceCall) -> None:
        coordinators = _get_coordinators(hass)
        if not coordinators:
            raise HomeAssistantError(f"{DOMAIN} er ikke indlæst")
        await coordinators[0].async_soft_turn_on(
            call.data["entity_id"],
            brightness_pct=call.data.get("brightness_pct"),
            transition=call.data.get("transition"),
        )

    async def handle_soft_turn_off(call: ServiceCall) -> None:
        coordinators = _get_coordinators(hass)
        if not coordinators:
            raise HomeAssistantError(f"{DOMAIN} er ikke indlæst")
        await coordinators[0].async_soft_turn_off(
            call.data["entity_id"],
            transition=call.data.get("transition"),
        )

    async def handle_set_mode(call: ServiceCall) -> None:
        mode: str = call.data["mode"]
        room_arg: str | None = call.data.get("room")
        for coordinator in _get_coordinators(hass):
            room_id = coordinator.resolve_room_id(room_arg)
            if room_id is not None:
                await coordinator.async_set_mode(room_id, mode)
                return
        raise HomeAssistantError(
            f"Kunne ikke finde rum '{room_arg or ''}' i {DOMAIN}"
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SOFT_TURN_ON,
        handle_soft_turn_on,
        schema=SOFT_TURN_ON_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SOFT_TURN_OFF,
        handle_soft_turn_off,
        schema=SOFT_TURN_OFF_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_MODE,
        handle_set_mode,
        schema=SET_MODE_SCHEMA,
    )
