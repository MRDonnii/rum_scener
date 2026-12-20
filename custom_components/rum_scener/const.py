"""Constants for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "rum_scener"
NAME = "Rum-Scener & Lys-Fade"

PLATFORMS: list[Platform] = [
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.BUTTON,
]

SIGNAL_UPDATE = f"{DOMAIN}_update"
STORAGE_KEY = f"{DOMAIN}.state"
STORAGE_VERSION = 1

# Service names
SERVICE_SOFT_TURN_ON = "soft_turn_on"
SERVICE_SOFT_TURN_OFF = "soft_turn_off"
SERVICE_SET_MODE = "set_mode"

# Global config keys
CONF_FADE_TAEND = "fade_taend"
CONF_FADE_SLUK = "fade_sluk"
CONF_ROOMS = "rooms"

# Room config keys
CONF_ROOM_ID = "room_id"
CONF_ROOM_NAME = "room_name"
CONF_MAIN_LIGHTS = "main_lights"
CONF_AMBIENT_LIGHTS = "ambient_lights"
CONF_MEDIA_PLAYER = "media_player"
CONF_PRESENCE_AUTOMATION = "presence_automation"
CONF_AUTO_FILMLYS = "auto_filmlys"
CONF_FILM_LYSSTYRKE = "film_lysstyrke"
CONF_SOVE_LYSSTYRKE = "sove_lysstyrke"

# Defaults
DEFAULT_ROOM_NAME = "Stue"
DEFAULT_FADE_TAEND = 0.8
DEFAULT_FADE_SLUK = 2.0
DEFAULT_FILM_LYSSTYRKE = 15
DEFAULT_SOVE_LYSSTYRKE = 10
DEFAULT_AUTO_FILMLYS = True

# Room modes
MODE_NORMAL = "normal"
MODE_FILMLYS = "filmlys"
MODE_SOVETILSTAND = "sovetilstand"
VALID_MODES: tuple[str, ...] = (MODE_NORMAL, MODE_FILMLYS, MODE_SOVETILSTAND)
