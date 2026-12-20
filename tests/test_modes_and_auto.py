"""Tests for mode transitions, auto-filmlys via media_player, and sleep watchdog."""

from __future__ import annotations

from custom_components.rum_scener.const import (
    MODE_FILMLYS,
    MODE_NORMAL,
    MODE_SOVETILSTAND,
)
from tests.conftest import make_room_config, setup_integration


async def test_filmlys_and_normal_transitions(hass) -> None:
    """Test switching to filmlys dims ambient lights, turns off main lights, and pauses presence."""
    hass.states.async_set("light.stue_loft", "on")
    hass.states.async_set("light.stue_hygge", "off")
    hass.states.async_set("automation.stue_presence", "on")

    _, coordinator, calls = await setup_integration(hass)

    await coordinator.async_set_mode("stue", MODE_FILMLYS)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_FILMLYS
    assert hass.states.get("switch.rum_scener_stue_filmlys").state == "on"
    assert hass.states.get("switch.rum_scener_stue_sovetilstand").state == "off"

    assert (
        "light",
        "turn_off",
        {"entity_id": ["light.stue_loft"], "transition": 2.0},
    ) in calls
    assert (
        "light",
        "turn_on",
        {"entity_id": ["light.stue_hygge"], "brightness_pct": 15, "transition": 0.8},
    ) in calls
    assert (
        "automation",
        "turn_off",
        {"entity_id": "automation.stue_presence"},
    ) in calls

    # Return to normal
    calls.clear()
    hass.states.async_set("light.stue_hygge", "on")
    await coordinator.async_set_mode("stue", MODE_NORMAL)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_NORMAL
    assert (
        "light",
        "turn_off",
        {"entity_id": ["light.stue_hygge"], "transition": 2.0},
    ) in calls
    assert (
        "automation",
        "turn_on",
        {"entity_id": "automation.stue_presence"},
    ) in calls


async def test_sovetilstand_priority_and_watchdog(hass) -> None:
    """Test sovetilstand overrides filmlys and turns off main lights if switched on."""
    hass.states.async_set("light.stue_loft", "on")
    hass.states.async_set("light.stue_hygge", "on")

    _, coordinator, calls = await setup_integration(hass)
    await coordinator.async_set_mode("stue", MODE_FILMLYS)
    calls.clear()

    await coordinator.async_set_mode("stue", MODE_SOVETILSTAND)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_SOVETILSTAND
    assert hass.states.get("switch.rum_scener_stue_filmlys").state == "off"
    assert hass.states.get("switch.rum_scener_stue_sovetilstand").state == "on"
    assert (
        "light",
        "turn_on",
        {"entity_id": ["light.stue_hygge"], "brightness_pct": 10, "transition": 0.8},
    ) in calls

    # Simulate unwanted main light turning on during sleep mode
    calls.clear()
    hass.states.async_set("light.stue_loft", "off")
    await hass.async_block_till_done()
    hass.states.async_set("light.stue_loft", "on")
    await hass.async_block_till_done()

    assert (
        "light",
        "turn_off",
        {"entity_id": ["light.stue_loft"], "transition": 2.0},
    ) in calls


async def test_auto_filmlys_media_player(hass) -> None:
    """Test TV playback triggers filmlys automatically and returns to normal when stopped."""
    hass.states.async_set("media_player.stue_tv", "idle")
    hass.states.async_set("light.stue_loft", "on")

    _, coordinator, calls = await setup_integration(hass)
    assert hass.states.get("switch.rum_scener_stue_auto_filmlys").state == "on"

    # Start playing -> enters filmlys
    hass.states.async_set("media_player.stue_tv", "playing")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_FILMLYS
    assert coordinator.states["stue"].auto_activated is True

    # Pause should keep filmlys active
    hass.states.async_set("media_player.stue_tv", "paused")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_FILMLYS

    # Stop / idle returns to normal
    hass.states.async_set("media_player.stue_tv", "idle")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_NORMAL


async def test_auto_filmlys_does_not_override_sovetilstand_or_when_disabled(hass) -> None:
    """Test auto-filmlys respects sovetilstand priority and disabled auto switch."""
    hass.states.async_set("media_player.stue_tv", "idle")
    _, coordinator, _ = await setup_integration(hass)

    # Sovetilstand blocks auto-filmlys
    await coordinator.async_set_mode("stue", MODE_SOVETILSTAND)
    hass.states.async_set("media_player.stue_tv", "playing")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_SOVETILSTAND

    # Return to normal and disable auto_filmlys switch
    await coordinator.async_set_mode("stue", MODE_NORMAL)
    hass.states.async_set("media_player.stue_tv", "idle")
    await hass.async_block_till_done()

    await hass.services.async_call(
        "switch",
        "turn_off",
        {"entity_id": "switch.rum_scener_stue_auto_filmlys"},
        blocking=True,
    )
    hass.states.async_set("media_player.stue_tv", "playing")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.rum_scener_stue_aktiv_tilstand").state == MODE_NORMAL


async def test_sovetilstand_zero_brightness_turns_off_ambient(hass) -> None:
    """Test sove_lysstyrke=0 turns off ambient lights instead of dimming them."""
    hass.states.async_set("light.stue_loft", "on")
    hass.states.async_set("light.stue_hygge", "on")

    room = make_room_config(sove_lysstyrke=0)
    _, coordinator, calls = await setup_integration(hass, rooms=[room])
    await coordinator.async_set_mode("stue", MODE_SOVETILSTAND)
    await hass.async_block_till_done()

    assert (
        "light",
        "turn_off",
        {"entity_id": ["light.stue_hygge"], "transition": 2.0},
    ) in calls
