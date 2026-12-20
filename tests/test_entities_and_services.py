"""Tests for Rum-Scener & Lys-Fade entities, numbers, buttons, and services."""

from __future__ import annotations

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.rum_scener.const import (
    DOMAIN,
    MODE_FILMLYS,
    MODE_NORMAL,
    MODE_SOVETILSTAND,
    SERVICE_SET_MODE,
    SERVICE_SOFT_TURN_OFF,
    SERVICE_SOFT_TURN_ON,
)
from tests.conftest import make_room_config, setup_integration


async def test_all_expected_entities_created(hass) -> None:
    """Verify exact entity IDs and initial states are registered."""
    await setup_integration(hass)

    expected_entities = [
        "switch.rum_scener_stue_filmlys",
        "switch.rum_scener_stue_sovetilstand",
        "switch.rum_scener_stue_auto_filmlys",
        "number.rum_scener_fade_taend",
        "number.rum_scener_fade_sluk",
        "number.rum_scener_stue_film_lysstyrke",
        "sensor.rum_scener_stue_aktiv_tilstand",
        "button.rum_scener_stue_normal",
    ]
    for entity_id in expected_entities:
        state = hass.states.get(entity_id)
        assert state is not None, f"Missing expected entity {entity_id}"

    assert hass.states.get("number.rum_scener_fade_taend").state == "0.8"
    assert hass.states.get("number.rum_scener_fade_sluk").state == "2.0"
    assert hass.states.get("number.rum_scener_stue_film_lysstyrke").state == "15.0"
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_NORMAL


async def test_switch_number_and_button_entities(hass) -> None:
    """Test switch toggles, live film brightness adjustment, and normal reset button."""
    hass.states.async_set("light.stue_loft", "on")
    _, _, calls = await setup_integration(hass)

    # Turn on filmlys via switch
    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": "switch.rum_scener_stue_filmlys"},
        blocking=True,
    )
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_FILMLYS

    # Adjust film brightness while filmlys is active -> updates ambient lights immediately
    calls.clear()
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.rum_scener_stue_film_lysstyrke", "value": 30},
        blocking=True,
    )
    assert hass.states.get("number.rum_scener_stue_film_lysstyrke").state == "30.0"
    assert (
        "light",
        "turn_on",
        {"entity_id": ["light.stue_hygge"], "brightness_pct": 30, "transition": 0.8},
    ) in calls

    # Press normal button -> returns to normal
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.rum_scener_stue_normal"},
        blocking=True,
    )
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_NORMAL
    assert hass.states.get("switch.rum_scener_stue_filmlys").state == "off"


async def test_soft_turn_on_and_off_services(hass) -> None:
    """Test soft_turn_on and soft_turn_off use global fade numbers and allow overrides."""
    _, _, calls = await setup_integration(hass)

    # Update global fade numbers via number entities
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.rum_scener_fade_taend", "value": 1.4},
        blocking=True,
    )
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.rum_scener_fade_sluk", "value": 3.2},
        blocking=True,
    )

    calls.clear()
    await hass.services.async_call(
        DOMAIN,
        SERVICE_SOFT_TURN_ON,
        {"entity_id": "light.stue_loft", "brightness_pct": 70},
        blocking=True,
    )
    assert (
        "light",
        "turn_on",
        {"entity_id": ["light.stue_loft"], "transition": 1.4, "brightness_pct": 70},
    ) in calls

    await hass.services.async_call(
        DOMAIN,
        SERVICE_SOFT_TURN_OFF,
        {"entity_id": ["light.stue_loft", "light.stue_hygge"]},
        blocking=True,
    )
    assert (
        "light",
        "turn_off",
        {"entity_id": ["light.stue_loft", "light.stue_hygge"], "transition": 3.2},
    ) in calls

    # Explicit transition overrides global fade
    calls.clear()
    await hass.services.async_call(
        DOMAIN,
        SERVICE_SOFT_TURN_ON,
        {"entity_id": "light.stue_loft", "transition": 4.5},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert (
        "light",
        "turn_on",
        {"entity_id": ["light.stue_loft"], "transition": 4.5},
    ) in calls


async def test_set_mode_service_single_and_multi_room(hass) -> None:
    """Test set_mode service works with optional room in single-room and required in multi-room."""
    await setup_integration(hass)

    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_MODE,
        {"mode": MODE_SOVETILSTAND},
        blocking=True,
    )
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_SOVETILSTAND

    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_MODE,
        {"room": "Stue", "mode": MODE_NORMAL},
        blocking=True,
    )
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_NORMAL


async def test_set_mode_unknown_room_raises(hass) -> None:
    """Test set_mode raises HomeAssistantError for unknown room or ambiguous multi-room."""
    rooms = [
        make_room_config("stue", "Stue"),
        make_room_config("sovevaerelse", "Soveværelse"),
    ]
    await setup_integration(hass, rooms=rooms)

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_MODE,
            {"mode": MODE_FILMLYS},
            blocking=True,
        )

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_SET_MODE,
            {"room": "ukendt", "mode": MODE_FILMLYS},
            blocking=True,
        )


async def test_unload_removes_services(hass) -> None:
    """Test unloading the config entry cleans up coordinator and services."""
    entry, _, _ = await setup_integration(hass)
    assert hass.services.has_service(DOMAIN, SERVICE_SOFT_TURN_ON)

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    assert not hass.services.has_service(DOMAIN, SERVICE_SOFT_TURN_ON)
    assert not hass.services.has_service(DOMAIN, SERVICE_SOFT_TURN_OFF)
    assert not hass.services.has_service(DOMAIN, SERVICE_SET_MODE)
