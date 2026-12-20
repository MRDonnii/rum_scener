"""Data models for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from homeassistant.util import slugify

from .const import (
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
    CONF_SOVE_LYSSTYRKE,
    DEFAULT_AUTO_FILMLYS,
    DEFAULT_FADE_SLUK,
    DEFAULT_FADE_TAEND,
    DEFAULT_FILM_LYSSTYRKE,
    DEFAULT_ROOM_NAME,
    DEFAULT_SOVE_LYSSTYRKE,
    MODE_NORMAL,
)


def _as_entity_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [str(item) for item in value if str(item).strip()]


def _as_optional_entity(value: Any) -> str | None:
    if not value or not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


@dataclass
class GlobalConfig:
    """House-wide light fade configuration."""

    fade_taend: float = DEFAULT_FADE_TAEND
    fade_sluk: float = DEFAULT_FADE_SLUK

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GlobalConfig:
        return cls(
            fade_taend=float(data.get(CONF_FADE_TAEND, DEFAULT_FADE_TAEND)),
            fade_sluk=float(data.get(CONF_FADE_SLUK, DEFAULT_FADE_SLUK)),
        )


@dataclass
class RoomConfig:
    """Configuration for a single room."""

    room_id: str
    room_name: str
    main_lights: list[str] = field(default_factory=list)
    ambient_lights: list[str] = field(default_factory=list)
    media_player: str | None = None
    presence_automation: str | None = None
    auto_filmlys: bool = DEFAULT_AUTO_FILMLYS
    film_lysstyrke: int = DEFAULT_FILM_LYSSTYRKE
    sove_lysstyrke: int = DEFAULT_SOVE_LYSSTYRKE

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RoomConfig:
        name = str(data.get(CONF_ROOM_NAME) or DEFAULT_ROOM_NAME).strip()
        raw_id = data.get(CONF_ROOM_ID) or slugify(name) or "rum"
        return cls(
            room_id=slugify(str(raw_id)),
            room_name=name,
            main_lights=_as_entity_list(data.get(CONF_MAIN_LIGHTS)),
            ambient_lights=_as_entity_list(data.get(CONF_AMBIENT_LIGHTS)),
            media_player=_as_optional_entity(data.get(CONF_MEDIA_PLAYER)),
            presence_automation=_as_optional_entity(data.get(CONF_PRESENCE_AUTOMATION)),
            auto_filmlys=bool(data.get(CONF_AUTO_FILMLYS, DEFAULT_AUTO_FILMLYS)),
            film_lysstyrke=int(round(float(data.get(CONF_FILM_LYSSTYRKE, DEFAULT_FILM_LYSSTYRKE)))),
            sove_lysstyrke=int(round(float(data.get(CONF_SOVE_LYSSTYRKE, DEFAULT_SOVE_LYSSTYRKE)))),
        )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            CONF_ROOM_ID: self.room_id,
            CONF_ROOM_NAME: self.room_name,
            CONF_MAIN_LIGHTS: list(self.main_lights),
            CONF_AMBIENT_LIGHTS: list(self.ambient_lights),
            CONF_AUTO_FILMLYS: self.auto_filmlys,
            CONF_FILM_LYSSTYRKE: self.film_lysstyrke,
            CONF_SOVE_LYSSTYRKE: self.sove_lysstyrke,
        }
        if self.media_player:
            data[CONF_MEDIA_PLAYER] = self.media_player
        if self.presence_automation:
            data[CONF_PRESENCE_AUTOMATION] = self.presence_automation
        return data


@dataclass
class RoomRuntimeState:
    """Mutable runtime state for a room."""

    mode: str = MODE_NORMAL
    auto_filmlys: bool = DEFAULT_AUTO_FILMLYS
    film_lysstyrke: int = DEFAULT_FILM_LYSSTYRKE
    auto_activated: bool = False
