"""WebSocket commands for the sidebar page (archive, stored messages, settings)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import (
    ARCHIVE_SIZES,
    CONF_AI_SINGLE,
    CONF_AI_TASK,
    CONF_ARCHIVE_MAX,
    CONF_ASK_ALEXA,
    CONF_ASK_SCRIPT,
    CONF_DOOR_WINDOW,
    CONF_EMERGENCY_INTERVAL,
    CONF_EMERGENCY_REPEATS,
    CONF_EMERGENCY_STEP,
    CONF_ENTRY_DOORS,
    CONF_HIGH_PRIORITY,
    CONF_HOLD,
    CONF_HOME_ENTITY,
    CONF_HOME_STATES,
    CONF_IMAGE_MERGE_SECONDS,
    CONF_IMAGES_SEPARATE,
    CONF_MAX_PENDING,
    CONF_NOTIFY,
    CONF_PANEL,
    CONF_PERSON,
    CONF_PERSONS,
    CONF_PET_MODE,
    CONF_PRESENCE,
    CONF_PUSH_ON_ARRIVAL,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_REPLAY_COUNT,
    CONF_RETURN_ROOM,
    CONF_ROOM_NAME,
    CONF_ROOMS,
    CONF_SPEAKER,
    CONF_TTS_ENTITY,
    DEFAULT_ARCHIVE_MAX,
    DEFAULT_DOOR_WINDOW,
    DEFAULT_EMERGENCY_INTERVAL,
    DEFAULT_EMERGENCY_REPEATS,
    DEFAULT_EMERGENCY_STEP,
    DEFAULT_IMAGE_MERGE_SECONDS,
    DEFAULT_MAX_PENDING,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_REPLAY_COUNT,
    DOMAIN,
    REPLAY_COUNTS,
    SIGNAL_UPDATE,
)

ENTITY_ID = vol.Any(None, "", cv.entity_id)


def _time(value: Any) -> str:
    text = str(value or "").strip()
    if len(text) == 5:
        text += ":00"
    cv.time(text)
    return text


ROOM_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ROOM_NAME): vol.All(cv.string, vol.Strip, vol.Length(min=1)),
        vol.Optional(CONF_SPEAKER): ENTITY_ID,
        vol.Optional(CONF_PRESENCE, default=[]): [cv.entity_id],
        vol.Optional(CONF_RETURN_ROOM, default=False): cv.boolean,
        vol.Optional(CONF_HOLD, default=0): vol.All(vol.Coerce(int), vol.Range(min=0, max=60)),
        vol.Optional(CONF_EMERGENCY_STEP, default=DEFAULT_EMERGENCY_STEP): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=10)
        ),
    },
    extra=vol.REMOVE_EXTRA,
)

PERSON_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PERSON): cv.entity_id,
        vol.Required(CONF_NOTIFY): vol.All(cv.string, vol.Match(r"^notify\.\w+$")),
    },
    extra=vol.REMOVE_EXTRA,
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_QUIET_START, default=DEFAULT_QUIET_START): _time,
        vol.Required(CONF_QUIET_END, default=DEFAULT_QUIET_END): _time,
        vol.Optional(CONF_HOME_ENTITY): ENTITY_ID,
        vol.Optional(CONF_HOME_STATES, default=[]): [cv.string],
        vol.Optional(CONF_AI_TASK): ENTITY_ID,
        vol.Optional(CONF_AI_SINGLE, default=True): cv.boolean,
        vol.Optional(CONF_TTS_ENTITY): ENTITY_ID,
        vol.Optional(CONF_PET_MODE, default=False): cv.boolean,
        vol.Optional(CONF_ENTRY_DOORS, default=[]): [cv.entity_id],
        vol.Optional(CONF_DOOR_WINDOW, default=DEFAULT_DOOR_WINDOW): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=60)
        ),
        vol.Optional(CONF_ASK_ALEXA, default=False): cv.boolean,
        vol.Optional(CONF_ASK_SCRIPT): ENTITY_ID,
        vol.Optional(CONF_MAX_PENDING, default=DEFAULT_MAX_PENDING): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=100)
        ),
        vol.Optional(CONF_PUSH_ON_ARRIVAL, default=True): cv.boolean,
        vol.Optional(CONF_HIGH_PRIORITY, default=True): cv.boolean,
        vol.Optional(CONF_IMAGES_SEPARATE, default=True): cv.boolean,
        vol.Optional(CONF_IMAGE_MERGE_SECONDS, default=DEFAULT_IMAGE_MERGE_SECONDS): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=600)
        ),
        vol.Optional(CONF_EMERGENCY_INTERVAL, default=DEFAULT_EMERGENCY_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=60)
        ),
        vol.Optional(CONF_EMERGENCY_REPEATS, default=DEFAULT_EMERGENCY_REPEATS): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=20)
        ),
        vol.Optional(CONF_ARCHIVE_MAX, default=DEFAULT_ARCHIVE_MAX): vol.All(
            vol.Coerce(int), vol.In([int(x) for x in ARCHIVE_SIZES])
        ),
        vol.Optional(CONF_REPLAY_COUNT, default=DEFAULT_REPLAY_COUNT): vol.All(
            vol.Coerce(int), vol.In([int(x) for x in REPLAY_COUNTS])
        ),
        vol.Optional(CONF_PANEL, default=True): cv.boolean,
        vol.Required(CONF_PERSONS): vol.All([PERSON_SCHEMA], vol.Length(min=1)),
        vol.Optional(CONF_ROOMS, default=[]): [ROOM_SCHEMA],
    },
    extra=vol.REMOVE_EXTRA,
)


def clean_options(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate settings from the page and drop what does not apply.

    Raises vol.Invalid with the path of the first wrong field.
    """
    opts = OPTIONS_SCHEMA(raw)
    for key in (CONF_HOME_ENTITY, CONF_AI_TASK, CONF_TTS_ENTITY, CONF_ASK_SCRIPT):
        if not opts.get(key):
            opts.pop(key, None)
    if not opts.get(CONF_HOME_ENTITY):
        opts.pop(CONF_HOME_STATES, None)
    if not opts.get(CONF_PET_MODE):
        opts.pop(CONF_ENTRY_DOORS, None)
    elif not opts.get(CONF_ENTRY_DOORS):
        raise vol.Invalid("pet mode needs at least one entry door", path=[CONF_ENTRY_DOORS])
    if opts.get(CONF_ASK_ALEXA) and not opts.get(CONF_ASK_SCRIPT):
        raise vol.Invalid("Alexa questions need a script", path=[CONF_ASK_SCRIPT])
    if not opts.get(CONF_ASK_ALEXA):
        opts.pop(CONF_ASK_SCRIPT, None)
    for room in opts[CONF_ROOMS]:
        if not room.get(CONF_SPEAKER):
            room[CONF_SPEAKER] = None
    names = [r[CONF_ROOM_NAME].lower() for r in opts[CONF_ROOMS]]
    if len(names) != len(set(names)):
        raise vol.Invalid("room names must be unique", path=[CONF_ROOMS])
    return opts


def _entry(hass: HomeAssistant):
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0] if entries else None


def _not_loaded(connection: websocket_api.ActiveConnection, msg_id: int) -> None:
    connection.send_error(msg_id, "not_loaded", "Domestic Intelligence Service is not set up")


@callback
def async_register(hass: HomeAssistant) -> None:
    for handler in (
        ws_data,
        ws_subscribe,
        ws_pending_delete,
        ws_pending_deliver,
        ws_pending_clear,
        ws_archive_clear,
        ws_config_get,
        ws_config_set,
    ):
        websocket_api.async_register_command(hass, handler)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/data"})
@callback
def ws_data(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Everything the page shows: archive, stored messages, state."""
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    manager = entry.runtime_data
    connection.send_result(
        msg["id"],
        {
            "archive": manager.archive.entries,
            "pending": manager.pending,
            "waiting": manager.waiting,
            "someone_home": manager.someone_home(),
            "last_delivery": manager.last_delivery.isoformat() if manager.last_delivery else None,
            "emergency_active": manager.emergency_active,
            "is_admin": connection.user.is_admin,
        },
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Tell the page whenever something changed (it then reloads the data)."""

    @callback
    def _changed() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], {"changed": True}))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_UPDATE, _changed)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/pending/delete", vol.Required("item_id"): str}
)
@websocket_api.async_response
async def ws_pending_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    found = await entry.runtime_data.async_delete_pending(msg["item_id"])
    connection.send_result(msg["id"], {"deleted": found})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/pending/deliver",
        vol.Optional("ids"): [str],
    }
)
@websocket_api.async_response
async def ws_pending_deliver(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Deliver stored messages now (all, or only the given ones)."""
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    await entry.runtime_data.async_deliver(only_ids=msg.get("ids"))
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/pending/clear"})
@websocket_api.async_response
async def ws_pending_clear(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    await entry.runtime_data.async_clear()
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/archive/clear"})
@websocket_api.require_admin
@callback
def ws_archive_clear(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    entry.runtime_data.archive.async_clear()
    connection.send_result(msg["id"])


def _notify_services(hass: HomeAssistant) -> list[str]:
    skip = {"send_message", "persistent_notification"}
    return sorted(
        f"notify.{name}"
        for name in hass.services.async_services_for_domain("notify")
        if name not in skip and not name.startswith("alexa_media")
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/config/get"})
@websocket_api.require_admin
@callback
def ws_config_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Current settings plus the choices the page needs."""
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    opts = dict(entry.options)
    defaults = OPTIONS_SCHEMA(
        {CONF_PERSONS: opts.get(CONF_PERSONS) or [{CONF_PERSON: "person.x", CONF_NOTIFY: "notify.x"}]}
    )
    defaults.pop(CONF_PERSONS, None)
    connection.send_result(
        msg["id"],
        {
            "options": {**defaults, **opts},
            "notify_services": _notify_services(hass),
            "archive_sizes": [int(x) for x in ARCHIVE_SIZES],
            "replay_counts": [int(x) for x in REPLAY_COUNTS],
        },
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/config/set", vol.Required("options"): dict}
)
@websocket_api.require_admin
@callback
def ws_config_set(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Save the settings; the integration reloads by itself afterwards."""
    entry = _entry(hass)
    if entry is None:
        _not_loaded(connection, msg["id"])
        return
    try:
        opts = clean_options(msg["options"])
    except vol.Invalid as err:
        path = ".".join(str(p) for p in err.path)
        connection.send_error(msg["id"], "invalid", f"{path}: {err.msg}" if path else err.msg)
        return
    hass.config_entries.async_update_entry(entry, options=opts)
    connection.send_result(msg["id"], {"options": opts})
