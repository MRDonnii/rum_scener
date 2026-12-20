"""Config flow and options flow for Rum-Scener & Lys-Fade."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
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
    CONF_ROOMS,
    CONF_SOVE_LYSSTYRKE,
    DEFAULT_AUTO_FILMLYS,
    DEFAULT_FADE_SLUK,
    DEFAULT_FADE_TAEND,
    DEFAULT_FILM_LYSSTYRKE,
    DEFAULT_ROOM_NAME,
    DEFAULT_SOVE_LYSSTYRKE,
    DOMAIN,
    NAME,
)


def _opt_entity(key: str, current: dict[str, Any]) -> vol.Optional:
    val = current.get(key)
    if not val:
        return vol.Optional(key)
    return vol.Optional(key, description={"suggested_value": val})


def _global_schema(current: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_FADE_TAEND,
                default=current.get(CONF_FADE_TAEND, DEFAULT_FADE_TAEND),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.0,
                    max=10.0,
                    step=0.1,
                    unit_of_measurement="s",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_FADE_SLUK,
                default=current.get(CONF_FADE_SLUK, DEFAULT_FADE_SLUK),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.0,
                    max=15.0,
                    step=0.1,
                    unit_of_measurement="s",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
        }
    )


def _room_fields(current: dict[str, Any]) -> dict[Any, Any]:
    return {
        vol.Required(
            CONF_ROOM_NAME,
            default=current.get(CONF_ROOM_NAME, DEFAULT_ROOM_NAME),
        ): selector.TextSelector(),
        vol.Optional(
            CONF_MAIN_LIGHTS,
            default=current.get(CONF_MAIN_LIGHTS, []),
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="light", multiple=True)
        ),
        vol.Optional(
            CONF_AMBIENT_LIGHTS,
            default=current.get(CONF_AMBIENT_LIGHTS, []),
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="light", multiple=True)
        ),
        _opt_entity(CONF_MEDIA_PLAYER, current): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="media_player")
        ),
        _opt_entity(CONF_PRESENCE_AUTOMATION, current): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="automation")
        ),
        vol.Required(
            CONF_AUTO_FILMLYS,
            default=current.get(CONF_AUTO_FILMLYS, DEFAULT_AUTO_FILMLYS),
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_FILM_LYSSTYRKE,
            default=current.get(CONF_FILM_LYSSTYRKE, DEFAULT_FILM_LYSSTYRKE),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=100,
                step=1,
                unit_of_measurement="%",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Required(
            CONF_SOVE_LYSSTYRKE,
            default=current.get(CONF_SOVE_LYSSTYRKE, DEFAULT_SOVE_LYSSTYRKE),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0,
                max=100,
                step=1,
                unit_of_measurement="%",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
    }


def _user_schema(current: dict[str, Any]) -> vol.Schema:
    fields = _room_fields(current)
    fields[
        vol.Required(
            CONF_FADE_TAEND,
            default=current.get(CONF_FADE_TAEND, DEFAULT_FADE_TAEND),
        )
    ] = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0.0,
            max=10.0,
            step=0.1,
            unit_of_measurement="s",
            mode=selector.NumberSelectorMode.BOX,
        )
    )
    fields[
        vol.Required(
            CONF_FADE_SLUK,
            default=current.get(CONF_FADE_SLUK, DEFAULT_FADE_SLUK),
        )
    ] = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0.0,
            max=15.0,
            step=0.1,
            unit_of_measurement="s",
            mode=selector.NumberSelectorMode.BOX,
        )
    )
    return vol.Schema(fields)


def _room_schema(current: dict[str, Any]) -> vol.Schema:
    return vol.Schema(_room_fields(current))


def _validate_room_input(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    name = str(user_input.get(CONF_ROOM_NAME, "")).strip()
    if not name or not slugify(name):
        errors[CONF_ROOM_NAME] = "invalid_room_name"
    return errors


def _build_room_dict(room_id: str, user_input: dict[str, Any]) -> dict[str, Any]:
    room_data: dict[str, Any] = {
        CONF_ROOM_ID: room_id,
        CONF_ROOM_NAME: str(user_input[CONF_ROOM_NAME]).strip(),
        CONF_MAIN_LIGHTS: list(user_input.get(CONF_MAIN_LIGHTS) or []),
        CONF_AMBIENT_LIGHTS: list(user_input.get(CONF_AMBIENT_LIGHTS) or []),
        CONF_AUTO_FILMLYS: bool(user_input.get(CONF_AUTO_FILMLYS, DEFAULT_AUTO_FILMLYS)),
        CONF_FILM_LYSSTYRKE: int(
            round(float(user_input.get(CONF_FILM_LYSSTYRKE, DEFAULT_FILM_LYSSTYRKE)))
        ),
        CONF_SOVE_LYSSTYRKE: int(
            round(float(user_input.get(CONF_SOVE_LYSSTYRKE, DEFAULT_SOVE_LYSSTYRKE)))
        ),
    }
    if user_input.get(CONF_MEDIA_PLAYER):
        room_data[CONF_MEDIA_PLAYER] = user_input[CONF_MEDIA_PLAYER]
    if user_input.get(CONF_PRESENCE_AUTOMATION):
        room_data[CONF_PRESENCE_AUTOMATION] = user_input[CONF_PRESENCE_AUTOMATION]
    return room_data


class RumScenerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Rum-Scener & Lys-Fade."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial setup step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_room_input(user_input)
            if not errors:
                room_id = slugify(str(user_input[CONF_ROOM_NAME]).strip()) or "rum"
                room_dict = _build_room_dict(room_id, user_input)
                options: dict[str, Any] = {
                    CONF_FADE_TAEND: float(
                        user_input.get(CONF_FADE_TAEND, DEFAULT_FADE_TAEND)
                    ),
                    CONF_FADE_SLUK: float(
                        user_input.get(CONF_FADE_SLUK, DEFAULT_FADE_SLUK)
                    ),
                    CONF_ROOMS: [room_dict],
                }
                return self.async_create_entry(title=NAME, data={}, options=options)

        return self.async_show_form(
            step_id="user",
            data_schema=_user_schema(user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> RumScenerOptionsFlow:
        """Return the options flow handler."""
        return RumScenerOptionsFlow(config_entry)


class RumScenerOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Rum-Scener & Lys-Fade."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry
        self._options: dict[str, Any] = {**config_entry.data, **config_entry.options}
        self._options.setdefault(CONF_ROOMS, [])
        self._selected_room_id: str | None = None

    def _rooms(self) -> list[dict[str, Any]]:
        return list(self._options.get(CONF_ROOMS, []))

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show options menu."""
        menu_options = ["global", "add_room"]
        if self._rooms():
            menu_options.extend(["edit_room", "remove_room"])
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    async def async_step_global(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit house-wide fade settings."""
        if user_input is not None:
            updated = {
                **self._options,
                CONF_FADE_TAEND: float(user_input[CONF_FADE_TAEND]),
                CONF_FADE_SLUK: float(user_input[CONF_FADE_SLUK]),
            }
            return self.async_create_entry(title="", data=updated)

        return self.async_show_form(
            step_id="global",
            data_schema=_global_schema(self._options),
        )

    async def async_step_add_room(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Add a new room."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_room_input(user_input)
            if not errors:
                rooms = self._rooms()
                base_id = slugify(str(user_input[CONF_ROOM_NAME]).strip()) or "rum"
                existing_ids = {r[CONF_ROOM_ID] for r in rooms}
                room_id = base_id
                idx = 2
                while room_id in existing_ids:
                    room_id = f"{base_id}_{idx}"
                    idx += 1
                rooms.append(_build_room_dict(room_id, user_input))
                updated = {**self._options, CONF_ROOMS: rooms}
                return self.async_create_entry(title="", data=updated)

        return self.async_show_form(
            step_id="add_room",
            data_schema=_room_schema(user_input or {CONF_ROOM_NAME: ""}),
            errors=errors,
        )

    async def async_step_edit_room(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Select a room to edit."""
        rooms = self._rooms()
        if not rooms:
            return self.async_abort(reason="no_rooms")

        if user_input is not None:
            self._selected_room_id = user_input[CONF_ROOM_ID]
            return await self.async_step_edit_room_form()

        options = [
            selector.SelectOptionDict(value=r[CONF_ROOM_ID], label=r[CONF_ROOM_NAME])
            for r in rooms
        ]
        schema = vol.Schema(
            {
                vol.Required(CONF_ROOM_ID): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="edit_room", data_schema=schema)

    async def async_step_edit_room_form(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit settings for the selected room."""
        rooms = self._rooms()
        current = next(
            (r for r in rooms if r[CONF_ROOM_ID] == self._selected_room_id), None
        )
        if current is None:
            return self.async_abort(reason="room_not_found")

        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_room_input(user_input)
            if not errors:
                new_room = _build_room_dict(self._selected_room_id or current[CONF_ROOM_ID], user_input)
                updated_rooms = [
                    new_room if r[CONF_ROOM_ID] == self._selected_room_id else r
                    for r in rooms
                ]
                updated = {**self._options, CONF_ROOMS: updated_rooms}
                return self.async_create_entry(title="", data=updated)

        return self.async_show_form(
            step_id="edit_room_form",
            data_schema=_room_schema(user_input or current),
            errors=errors,
        )

    async def async_step_remove_room(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Remove a configured room."""
        rooms = self._rooms()
        if not rooms:
            return self.async_abort(reason="no_rooms")

        if user_input is not None:
            target_id = user_input[CONF_ROOM_ID]
            updated_rooms = [r for r in rooms if r[CONF_ROOM_ID] != target_id]
            updated = {**self._options, CONF_ROOMS: updated_rooms}
            return self.async_create_entry(title="", data=updated)

        options = [
            selector.SelectOptionDict(value=r[CONF_ROOM_ID], label=r[CONF_ROOM_NAME])
            for r in rooms
        ]
        schema = vol.Schema(
            {
                vol.Required(CONF_ROOM_ID): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="remove_room", data_schema=schema)
