"""Tests for Rum-Scener & Lys-Fade config flow and options flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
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


async def test_user_flow_creates_entry(hass) -> None:
    """Test initial user config flow creates entry with global fade + first room."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: "Stue",
            CONF_MAIN_LIGHTS: ["light.stue_loft"],
            CONF_AMBIENT_LIGHTS: ["light.stue_hygge"],
            CONF_MEDIA_PLAYER: "media_player.stue_tv",
            CONF_PRESENCE_AUTOMATION: "automation.stue_presence",
            CONF_AUTO_FILMLYS: True,
            CONF_FADE_TAEND: 0.8,
            CONF_FADE_SLUK: 2.0,
            CONF_FILM_LYSSTYRKE: 15,
            CONF_SOVE_LYSSTYRKE: 10,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == NAME
    options = result["options"]
    assert options[CONF_FADE_TAEND] == 0.8
    assert options[CONF_FADE_SLUK] == 2.0
    assert len(options[CONF_ROOMS]) == 1
    room = options[CONF_ROOMS][0]
    assert room[CONF_ROOM_ID] == "stue"
    assert room[CONF_ROOM_NAME] == "Stue"
    assert room[CONF_FILM_LYSSTYRKE] == 15
    assert room[CONF_SOVE_LYSSTYRKE] == 10


async def test_user_flow_rejects_empty_room_name(hass) -> None:
    """Test invalid empty room name triggers validation error."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: "   ",
            CONF_MAIN_LIGHTS: [],
            CONF_AMBIENT_LIGHTS: [],
            CONF_AUTO_FILMLYS: True,
            CONF_FADE_TAEND: 0.8,
            CONF_FADE_SLUK: 2.0,
            CONF_FILM_LYSSTYRKE: 15,
            CONF_SOVE_LYSSTYRKE: 10,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_ROOM_NAME: "invalid_room_name"}


async def test_single_instance_allowed(hass) -> None:
    """Test creating a second config entry aborts."""
    entry = MockConfigEntry(domain=DOMAIN, title=NAME, data={}, options={CONF_ROOMS: []})
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_options_flow_global_and_room_crud(hass) -> None:
    """Test options flow: update global fades, add room, edit room, remove room."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=NAME,
        data={},
        options={
            CONF_FADE_TAEND: 0.8,
            CONF_FADE_SLUK: 2.0,
            CONF_ROOMS: [
                {
                    CONF_ROOM_ID: "stue",
                    CONF_ROOM_NAME: "Stue",
                    CONF_MAIN_LIGHTS: ["light.stue_loft"],
                    CONF_AMBIENT_LIGHTS: [],
                    CONF_AUTO_FILMLYS: True,
                    CONF_FILM_LYSSTYRKE: 15,
                    CONF_SOVE_LYSSTYRKE: 10,
                }
            ],
        },
    )
    entry.add_to_hass(hass)

    # 1. Update global fade times
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "global"}
    )
    assert result["step_id"] == "global"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_FADE_TAEND: 1.2, CONF_FADE_SLUK: 3.5}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_FADE_TAEND] == 1.2
    assert entry.options[CONF_FADE_SLUK] == 3.5

    # 2. Add a second room
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "add_room"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: "Soveværelse",
            CONF_MAIN_LIGHTS: ["light.sove_loft"],
            CONF_AMBIENT_LIGHTS: ["light.sove_natlampe"],
            CONF_AUTO_FILMLYS: False,
            CONF_FILM_LYSSTYRKE: 20,
            CONF_SOVE_LYSSTYRKE: 5,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert len(entry.options[CONF_ROOMS]) == 2
    assert entry.options[CONF_ROOMS][1][CONF_ROOM_ID] == "sovevaerelse"

    # 3. Edit the added room
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "edit_room"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_ROOM_ID: "sovevaerelse"}
    )
    assert result["step_id"] == "edit_room_form"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: "Soveværelse",
            CONF_MAIN_LIGHTS: ["light.sove_loft"],
            CONF_AMBIENT_LIGHTS: ["light.sove_natlampe"],
            CONF_AUTO_FILMLYS: False,
            CONF_FILM_LYSSTYRKE: 25,
            CONF_SOVE_LYSSTYRKE: 8,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    edited = next(r for r in entry.options[CONF_ROOMS] if r[CONF_ROOM_ID] == "sovevaerelse")
    assert edited[CONF_FILM_LYSSTYRKE] == 25
    assert edited[CONF_SOVE_LYSSTYRKE] == 8

    # 4. Remove the added room
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "remove_room"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_ROOM_ID: "sovevaerelse"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert [r[CONF_ROOM_ID] for r in entry.options[CONF_ROOMS]] == ["stue"]
