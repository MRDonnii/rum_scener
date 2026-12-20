"""Shared test fixtures for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.rum_scener.const import (
    CONF_AMBIENT_LIGHTS,
    CONF_AUTO_FILMLYS,
    CONF_FADE_SLUK,
    CONF_FADE_TAEND,
    CONF_FILM_LYSSTYRKE,
    CONF_MAIN_LIGHTS,
    CONF_MEDIA_PLAYER,
    CONF_PRESENCE_AUTOMATION,
    CONF_ROOM_ID,
    CONF_ROOM_NAME,
    CONF_ROOMS,
    CONF_SOVE_LYSSTYRKE,
    DOMAIN,
    NAME,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading custom integrations in tests."""
    yield


def register_mock_services(hass) -> list[tuple[str, str, dict[str, Any]]]:
    """Register lightweight spy services and record all service calls."""
    from homeassistant.const import EVENT_CALL_SERVICE

    calls: list[tuple[str, str, dict[str, Any]]] = []

    def _on_call_service(event):
        calls.append(
            (
                event.data["domain"],
                event.data["service"],
                dict(event.data.get("service_data", {})),
            )
        )

    hass.bus.async_listen(EVENT_CALL_SERVICE, _on_call_service)

    async def _noop(call):
        return None

    for domain, service in [
        ("light", "turn_on"),
        ("light", "turn_off"),
        ("automation", "turn_on"),
        ("automation", "turn_off"),
    ]:
        if not hass.services.has_service(domain, service):
            hass.services.async_register(domain, service, _noop)

    return calls


def make_room_config(
    room_id: str = "stue",
    room_name: str = "Stue",
    **overrides: Any,
) -> dict[str, Any]:
    """Create a generic room config dictionary."""
    base: dict[str, Any] = {
        CONF_ROOM_ID: room_id,
        CONF_ROOM_NAME: room_name,
        CONF_MAIN_LIGHTS: [f"light.{room_id}_loft"],
        CONF_AMBIENT_LIGHTS: [f"light.{room_id}_hygge"],
        CONF_MEDIA_PLAYER: f"media_player.{room_id}_tv",
        CONF_PRESENCE_AUTOMATION: f"automation.{room_id}_presence",
        CONF_AUTO_FILMLYS: True,
        CONF_FILM_LYSSTYRKE: 15,
        CONF_SOVE_LYSSTYRKE: 10,
    }
    base.update(overrides)
    return base


async def setup_integration(
    hass,
    *,
    rooms: list[dict[str, Any]] | None = None,
    fade_taend: float = 0.8,
    fade_sluk: float = 2.0,
):
    """Set up a MockConfigEntry and return (entry, coordinator, service_calls)."""
    calls = register_mock_services(hass)
    options: dict[str, Any] = {
        CONF_FADE_TAEND: fade_taend,
        CONF_FADE_SLUK: fade_sluk,
        CONF_ROOMS: rooms if rooms is not None else [make_room_config()],
    }
    entry = MockConfigEntry(domain=DOMAIN, title=NAME, data={}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = hass.data[DOMAIN][entry.entry_id]
    return entry, coordinator, calls
