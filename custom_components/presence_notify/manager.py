"""Core logic of Domestic Intelligence Service.

Responsibilities:
- send: push to persons at home and announce on speakers in earshot,
  or store the message when nobody is home
- pending store: persistent, duplicates are merged and counted
- arrival: after someone comes home, wait for the first motion in a
  "return room" and deliver everything there as one briefing
- priorities: emergency (all channels, repeated until acknowledged),
  urgent, normal, low
- clear: remove a tagged notification from all phones and from the store
"""

from __future__ import annotations

import asyncio
import difflib
import json
from functools import partial
import os
import uuid
from collections.abc import Callable
from datetime import datetime, time
import logging
import re
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from .archive import Archive, SenderTracker
from .const import (
    ACTION_PREFIX,
    CONF_AI_SINGLE,
    CONF_AI_TASK,
    CONF_ARCHIVE_MAX,
    CONF_REPLAY_COUNT,
    DEFAULT_ARCHIVE_MAX,
    DEFAULT_REPLAY_COUNT,
    KIND_ASK,
    KIND_SEND,
    CONF_DOOR_WINDOW,
    CONF_EMERGENCY_INTERVAL,
    CONF_EMERGENCY_REPEATS,
    CONF_EMERGENCY_STEP,
    CONF_ENTRY_DOORS,
    CONF_PET_MODE,
    CONF_ASK_ALEXA,
    CONF_ASK_SCRIPT,
    CONF_HIGH_PRIORITY,
    CONF_HOLD,
    CONF_HOME_ENTITY,
    CONF_HOME_STATES,
    CONF_IMAGE_MERGE_SECONDS,
    CONF_IMAGES_SEPARATE,
    CONF_MAX_PENDING,
    CONF_NOTIFY,
    CONF_PERSON,
    CONF_PERSONS,
    CONF_PRESENCE,
    CONF_PUSH_ON_ARRIVAL,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_RETURN_ROOM,
    CONF_ROOM_NAME,
    CONF_ROOMS,
    CONF_SPEAKER,
    CONF_TTS_ENTITY,
    DEFAULT_DOOR_WINDOW,
    DEFAULT_EMERGENCY_INTERVAL,
    DEFAULT_EMERGENCY_REPEATS,
    DEFAULT_EMERGENCY_STEP,
    DEFAULT_REMIND_EVERY,
    DEFAULT_REMIND_MAX,
    DEFAULT_IMAGE_MERGE_SECONDS,
    DEFAULT_MAX_PENDING,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DOMAIN,
    EMERGENCY_DATA,
    EVENT_DELIVERED,
    HIGH_PRIORITY_DATA,
    LOW_PRIORITY_DATA,
    PERSON_HOME_STATES,
    PRESENCE_ON_STATES,
    PRIORITY_EMERGENCY,
    PRIORITY_LOW,
    PRIORITY_NORMAL,
    PRIORITY_URGENT,
    PUSH_TO_ABSENT,
    PUSH_TO_ALL,
    PUSH_TO_PRESENT,
    ANSWER_CHOICE,
    ANSWER_NUMBER,
    ANSWER_TEXT,
    ANSWER_YES_NO,
    SIGNAL_UPDATE,
    STORAGE_KEY,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)

# Reminders without a pending repetition are forgotten after this many days
REMINDER_MAX_AGE_DAYS = 7
REMINDER_DONE_PREFIX = "PN_REMDONE_"
REMINDER_LATER_PREFIX = "PN_REMLATER_"

AI_TIMEOUT = 60
AI_ATTEMPTS = 2

# Emergency announcements: how long to keep the raised volume. Alexa returns
# before it has finished speaking, so the duration is estimated from the text.
ANNOUNCE_BASE_SECONDS = 4.0
ANNOUNCE_SECONDS_PER_CHAR = 0.07
ANNOUNCE_MAX_SECONDS = 60.0
VOLUME_SETTLE_SECONDS = 1.0
# Alexa Media only reports the volume while a device is playing, so Alexa
# speakers are raised/lowered relatively with a text command (as if spoken)
ALEXA_VOLUME_SETTLE_SECONDS = 3.0
# After a question was answered another way, Alexa still replies to a late
# answer for this long after she asked
ALEXA_LATE_SECONDS = 60.0

TEXTS = {
    "de": {
        "yes": "Ja",
        "no": "Nein",
        "forward": "Weitergeben",
        "forwarded": "(von {name} weitergegeben)",
        "decided": "{who} hat entschieden: {result}.",
        "by_alexa": "Per Alexa entschieden",
        "decided_alexa": "Per Alexa entschieden: {result}.",
        "answered": "{who} hat geantwortet: {value}.",
        "answered_alexa": "Per Alexa geantwortet: {value}.",
        "ok_answer": "Alles klar: {value}.",
        "late_answered": "Danke, {who} hat bereits geantwortet: {value}.",
        "late_answered_anon": "Danke, es wurde bereits geantwortet: {value}.",
        "not_understood": "Das habe ich nicht verstanden.",
        "not_understood_number": "Das habe ich nicht verstanden. Bitte sag nur die Zahl, ohne Einheit.",
        "reply": "Antworten",
        "send": "Senden",
        "options": "Möglichkeiten: {options}",
        "placeholder_choice": "Eine der Möglichkeiten",
        "placeholder_number": "Zahl",
        "placeholder_text": "Antwort",
        "hint_choice": "Bitte eine der Möglichkeiten antworten: {options}",
        "hint_number": "Bitte mit einer Zahl antworten.",
        "decimal": ",",
        "result_yes": "ja",
        "result_no": "nein",
        "ok_yes": "Alles klar.",
        "ok_no": "In Ordnung, vielleicht später.",
        "missed": "Verpasst",
        "welcome": "Willkommen zu Hause",
        "times": "{n}-mal, zuerst {first}",
        "times_short": "{n}-mal",
        "fallback": "{n} Meldungen: ",
        "prompt": (
            "Du bekommst Smart-Home-Meldungen, die eingegangen sind, während "
            "niemand zu Hause war (Format: Datum Uhrzeit Titel: Text). Fasse sie "
            "zu EINER kurzen, natürlich klingenden Ansage auf Deutsch zusammen, "
            "die ein Sprachassistent vorliest. Regeln: Gleiches oder Ähnliches "
            "zusammenfassen statt wiederholen; Wichtiges zuerst; Uhrzeiten nur "
            "nennen, wenn sie hilfreich sind; keine Begrüßung (die kommt schon "
            "davor); keine Emojis, kein Markdown, keine Aufzählungszeichen; "
            "höchstens vier Sätze. Steht bei einer Meldung, dass sie mehrfach "
            "aufgetreten ist, erwähne das natürlich (z. B. dreimal). Antworte "
            "nur mit dem Ansagetext.\n\nMeldungen:\n{items}"
        ),
        "item_repeat": " [{n}-mal aufgetreten, zuerst {first}]",
        "replay_none": "Es gibt keine Meldungen.",
        "replay_fallback_one": "Die letzte Meldung: ",
        "replay_fallback": "Die letzten {n} Meldungen: ",
        "replay_prompt": (
            "Du bekommst die letzten Smart-Home-Meldungen (Format: Datum Uhrzeit "
            "Titel: Text), älteste zuerst. Jemand hat gefragt, was es Neues gibt. "
            "Fasse sie zu EINER kurzen, natürlich klingenden Ansage auf Deutsch "
            "zusammen, die ein Sprachassistent vorliest. Regeln: Neueste zuerst; "
            "Gleiches oder Ähnliches zusammenfassen statt wiederholen; ungefähre "
            "Uhrzeit oder 'vorhin'/'gestern' nennen, wenn hilfreich; keine "
            "Begrüßung; keine Emojis, kein Markdown, keine Aufzählungszeichen; "
            "höchstens vier Sätze. Antworte nur mit dem Ansagetext.\n\n"
            "Meldungen:\n{items}"
        ),
        "reminder_sender": "Erinnerung",
        "seen": "Gesehen",
        "acked": "{who} hat den Notfall quittiert.",
        "acked_alexa": "Notfall per Alexa quittiert.",
        "acked_anon": "Der Notfall wurde quittiert.",
        "heard": "Hast du das gehört?",
        "heard_ok": "Danke, ich habe quittiert.",
        "late_acked": "Danke, der Notfall wurde bereits von {who} quittiert.",
        "late_acked_anon": "Danke, der Notfall wurde bereits quittiert.",
        "late_fixed": "Danke, das Problem ist bereits behoben.",
        "late_decided": "Danke, {who} hat bereits mit {result} entschieden.",
        "late_decided_anon": "Danke, es wurde bereits mit {result} entschieden.",
        "result_yes_cap": "Ja",
        "result_no_cap": "Nein",
        "remind_done": "Erledigt",
        "remind_later": "Später erinnern",
        "remind_count": " ({n}-mal verschoben)",
        "vol_up": "Lautstärke um {n} erhöhen",
        "vol_down": "Lautstärke um {n} verringern",
    },
    "en": {
        "yes": "Yes",
        "no": "No",
        "forward": "Pass on",
        "forwarded": "(passed on by {name})",
        "decided": "{who} decided: {result}.",
        "by_alexa": "Decided via Alexa",
        "decided_alexa": "Decided via Alexa: {result}.",
        "answered": "{who} answered: {value}.",
        "answered_alexa": "Answered via Alexa: {value}.",
        "ok_answer": "All right: {value}.",
        "late_answered": "Thanks, {who} already answered: {value}.",
        "late_answered_anon": "Thanks, it was already answered: {value}.",
        "not_understood": "Sorry, I did not understand that.",
        "not_understood_number": "Sorry, I did not understand that. Please say just the number, without a unit.",
        "reply": "Reply",
        "send": "Send",
        "options": "Options: {options}",
        "placeholder_choice": "One of the options",
        "placeholder_number": "Number",
        "placeholder_text": "Answer",
        "hint_choice": "Please reply with one of the options: {options}",
        "hint_number": "Please reply with a number.",
        "decimal": ".",
        "result_yes": "yes",
        "result_no": "no",
        "ok_yes": "All right.",
        "ok_no": "Okay, maybe later.",
        "missed": "Missed",
        "welcome": "Welcome home",
        "times": "{n} times, first at {first}",
        "times_short": "{n} times",
        "fallback": "{n} notifications: ",
        "prompt": (
            "You receive smart home notifications that arrived while nobody was "
            "home (format: date time title: text). Summarize them into ONE short, "
            "natural sounding announcement in English that a voice assistant "
            "reads out. Rules: merge identical or similar items instead of "
            "repeating them; most important first; only mention times when "
            "helpful; no greeting (it is added before); no emojis, no markdown, "
            "no bullet points; at most four sentences. If an item occurred "
            "several times, mention it naturally (e.g. three times). Reply with "
            "the announcement text only.\n\nNotifications:\n{items}"
        ),
        "item_repeat": " [occurred {n} times, first at {first}]",
        "replay_none": "There are no notifications.",
        "replay_fallback_one": "The last notification: ",
        "replay_fallback": "The last {n} notifications: ",
        "replay_prompt": (
            "You receive the latest smart home notifications (format: date time "
            "title: text), oldest first. Someone asked what is new. Summarize "
            "them into ONE short, natural sounding announcement in English that "
            "a voice assistant reads out. Rules: newest first; merge identical "
            "or similar items instead of repeating them; mention the rough time "
            "or 'earlier'/'yesterday' when helpful; no greeting; no emojis, no "
            "markdown, no bullet points; at most four sentences. Reply with the "
            "announcement text only.\n\nNotifications:\n{items}"
        ),
        "reminder_sender": "Reminder",
        "seen": "Seen",
        "acked": "{who} acknowledged the emergency.",
        "acked_alexa": "Emergency acknowledged via Alexa.",
        "acked_anon": "The emergency was acknowledged.",
        "heard": "Did you hear that?",
        "heard_ok": "Thanks, acknowledged.",
        "late_acked": "Thanks, {who} already acknowledged the emergency.",
        "late_acked_anon": "Thanks, the emergency was already acknowledged.",
        "late_fixed": "Thanks, the problem is already solved.",
        "late_decided": "Thanks, {who} already decided: {result}.",
        "late_decided_anon": "Thanks, it was already decided: {result}.",
        "result_yes_cap": "yes",
        "result_no_cap": "no",
        "remind_done": "Done",
        "remind_later": "Remind me later",
        "remind_count": " (snoozed {n} times)",
        "vol_up": "turn the volume up by {n}",
        "vol_down": "turn the volume down by {n}",
    },
}

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
_NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


def _norm(text: Any) -> str:
    """Lower case, umlauts spelled out, punctuation removed, single spaces."""
    text = str(text).lower().translate(_UMLAUTS)
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def _match_option(value: Any, options: list[str]) -> str | None:
    """Find the option meant by a spoken or typed answer.

    Exact match, then a number as position (1 = first option), then a unique
    partial match, then the closest spelling.
    """
    if value is None or not options:
        return None
    wanted = _norm(value)
    if not wanted:
        return None
    normed = [_norm(o) for o in options]
    if wanted in normed:
        return options[normed.index(wanted)]
    if wanted.isdigit() and 1 <= int(wanted) <= len(options):
        return options[int(wanted) - 1]
    partial = [o for o, n in zip(options, normed) if n and (n in wanted or wanted in n)]
    if len(partial) == 1:
        return partial[0]
    close = difflib.get_close_matches(wanted, normed, n=1, cutoff=0.6)
    if close:
        return options[normed.index(close[0])]
    return None


def _parse_number(value: Any) -> int | float | None:
    """Number from an answer: 3, "3", "2,5", "etwa 20 Grad" -> 20."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        found = _NUMBER_RE.search(str(value))
        if not found:
            return None
        number = float(found.group().replace(",", "."))
    return int(number) if number.is_integer() else number


_DATE_TYPES = ("ResponseDateTime", "ResponseDate", "ResponseTime", "ResponseDuration")


def _format_datetime(raw: Any) -> str | None:
    """Readable text from the skill's date/time answer, e.g. 24.11.2026 18:30."""
    data = raw
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except ValueError:
            return None
    if not isinstance(data, dict):
        return None
    parts = []
    day, month, year = data.get("day"), data.get("month"), data.get("year")
    if day and month:
        parts.append(f"{int(day):02d}.{int(month):02d}." + (str(year) if year else ""))
    hour, minute = data.get("hour"), data.get("minute")
    if hour is not None:
        parts.append(f"{int(hour):02d}:{int(minute or 0):02d}")
    return " ".join(parts) or None


_NON_LATIN1 = re.compile(r"[^\x00-\xFF]")
CAMERA_PROXY_PREFIX = "/api/camera_proxy/"
SNAPSHOT_KEEP_SECONDS = 15 * 60


def _clean_data(data: dict[str, Any] | None) -> dict[str, Any]:
    """Push data without internal keys."""
    return {k: v for k, v in (data or {}).items() if not k.startswith("_")}


def _merge_push(base: dict[str, Any], extras: dict[str, Any] | None) -> dict[str, Any]:
    """Push data from a priority preset plus the caller's data.

    Keys given by the caller win; the iOS ``push`` block is merged key by key,
    so e.g. a custom sound keeps the interruption level.
    """
    extras = dict(extras or {})
    merged = {**base, **extras}
    if isinstance(extras.get("push"), dict) and isinstance(base.get("push"), dict):
        merged["push"] = {**base["push"], **extras["push"]}
    return merged


def _with_priority(extras: dict[str, Any] | None) -> dict[str, Any]:
    """Push data with high priority for Android and iOS."""
    return _merge_push(HIGH_PRIORITY_DATA, extras)


def _escape_ssml(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _announce_seconds(text: str) -> float:
    return min(ANNOUNCE_BASE_SECONDS + ANNOUNCE_SECONDS_PER_CHAR * len(text), ANNOUNCE_MAX_SECONDS)


def _button_id(title: str) -> str:
    slug = slugify(title).upper()
    return f"{ACTION_PREFIX}{slug or 'ACTION'}"


def _with_actions(
    data: dict[str, Any], actions: list[dict[str, str]] | None
) -> dict[str, Any]:
    """Turn the form-based buttons into Companion app push actions.

    Each button has a title and optionally an ID (sent back in the
    ``mobile_app_notification_action`` event) or a link to open.
    """
    if not actions:
        return data
    buttons = list(data.get("actions") or [])
    for item in actions:
        title = (item.get("title") or "").strip()
        if not title:
            continue
        uri = (item.get("uri") or "").strip()
        if uri:
            buttons.append({"action": "URI", "title": title, "uri": uri})
        else:
            action = (item.get("action") or "").strip() or _button_id(title)
            buttons.append({"action": action, "title": title})
    return {**data, "actions": buttons} if buttons else data


def _parse_time(value: str | None, default: str) -> time:
    parsed = dt_util.parse_time(value or default)
    return parsed or dt_util.parse_time(default)  # type: ignore[return-value]


class PresenceNotifyManager:
    """Holds state and logic for one config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.pending: list[dict[str, Any]] = []
        self.last_delivery: datetime | None = None
        self.waiting: bool = False
        self._unsubs: list[Callable[[], None]] = []
        self._wait_unsub: Callable[[], None] | None = None
        self._someone_home: bool = False
        self._deliver_lock = asyncio.Lock()
        self._prepared: tuple[list[dict[str, Any]], str, str] | None = None
        self._last_door_open: datetime | None = None
        self._armed: bool = False
        self._emergencies: dict[str, dict[str, Any]] = {}
        # tag -> due time (UTC timestamp) for "remove after X minutes"
        self._expiries: dict[str, float] = {}
        self._expiry_unsubs: dict[str, Callable[[], None]] = {}
        # reminder id -> {"tag", "title", "message", "data", "speakers", ...}
        self._reminders: dict[str, dict[str, Any]] = {}
        self._reminder_unsubs: dict[str, Callable[[], None]] = {}
        self.archive = Archive(
            hass, lambda: int(self.options.get(CONF_ARCHIVE_MAX, DEFAULT_ARCHIVE_MAX))
        )
        self.senders = SenderTracker(hass)

    # ------------------------------------------------------------------ config

    @property
    def options(self) -> dict[str, Any]:
        return {**self.entry.data, **self.entry.options}

    @property
    def persons(self) -> list[dict[str, str]]:
        return self.options.get(CONF_PERSONS, [])

    @property
    def rooms(self) -> list[dict[str, Any]]:
        return self.options.get(CONF_ROOMS, [])

    @property
    def lang(self) -> str:
        return "de" if (self.hass.config.language or "").startswith("de") else "en"

    @property
    def texts(self) -> dict[str, str]:
        return TEXTS[self.lang]

    # --------------------------------------------------------------- lifecycle

    async def async_setup(self) -> None:
        """Load stored messages and start listening for arrivals."""
        stored = await self._store.async_load() or {}
        self.pending = stored.get("pending", [])
        for item in self.pending:
            item.setdefault("id", uuid.uuid4().hex[:12])
        last = stored.get("last_delivery")
        self.last_delivery = dt_util.parse_datetime(last) if last else None
        self._expiries = {
            str(tag): float(due) for tag, due in (stored.get("expiries") or {}).items()
        }
        for tag, due in list(self._expiries.items()):
            self._schedule_expiry(tag, due)
        oldest = dt_util.utcnow().timestamp() - REMINDER_MAX_AGE_DAYS * 86400
        self._reminders = {
            rid: rem
            for rid, rem in (stored.get("reminders") or {}).items()
            if rem.get("due") or float(rem.get("ts", 0)) >= oldest
        }
        for rid, rem in self._reminders.items():
            if rem.get("due"):
                self._schedule_reminder(rid, float(rem["due"]))
        await self.archive.async_load()
        self._unsubs.extend(self.senders.async_start())
        self._unsubs.append(
            self.hass.bus.async_listen(
                "mobile_app_notification_action", self._handle_reminder_action
            )
        )

        await self.hass.async_add_executor_job(self._cleanup_orphans)
        self._someone_home = self.someone_home()
        person_ids = [p[CONF_PERSON] for p in self.persons]
        if home_entity := self.options.get(CONF_HOME_ENTITY):
            person_ids.append(home_entity)
        if person_ids:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, person_ids, self._handle_person_change
                )
            )
        doors = self.options.get(CONF_ENTRY_DOORS) or []
        if self.options.get(CONF_PET_MODE) and doors:
            self._unsubs.append(
                async_track_state_change_event(self.hass, doors, self._handle_door)
            )
        # Messages left over from before a restart: wait again if someone is home
        if self.pending and self._someone_home:
            self._start_waiting()

    @callback
    def async_unload(self) -> None:
        self._stop_waiting()
        for emergency in list(self._emergencies.values()):
            if task := emergency.get("task"):
                task.cancel()
        self._emergencies.clear()
        for unsub in self._expiry_unsubs.values():
            unsub()
        self._expiry_unsubs.clear()
        for unsub in self._reminder_unsubs.values():
            unsub()
        self._reminder_unsubs.clear()
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    async def _async_save(self) -> None:
        await self._store.async_save(
            {
                "pending": self.pending,
                "last_delivery": self.last_delivery.isoformat()
                if self.last_delivery
                else None,
                "expiries": self._expiries,
                "reminders": self._reminders,
            }
        )
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    # ---------------------------------------------------------------- presence

    def someone_home(self) -> bool:
        """Home source entity (e.g. a house mode) if set, otherwise the persons."""
        home_entity = self.options.get(CONF_HOME_ENTITY)
        if home_entity:
            state = self.hass.states.get(home_entity)
            home_states = self.options.get(CONF_HOME_STATES) or list(PERSON_HOME_STATES)
            return state is not None and state.state in home_states
        return any(
            (state := self.hass.states.get(p[CONF_PERSON])) is not None
            and state.state in PERSON_HOME_STATES
            for p in self.persons
        )

    def persons_home(self) -> list[dict[str, str]]:
        home = [
            p
            for p in self.persons
            if (state := self.hass.states.get(p[CONF_PERSON])) is not None
            and state.state in PERSON_HOME_STATES
        ]
        if not home and self.options.get(CONF_HOME_ENTITY) and self.someone_home():
            # house mode says "home" but no person is tracked as home: push to all
            return list(self.persons)
        return home

    def _room_recency(self, room: dict[str, Any]) -> float | None:
        """How recently someone was detected in the room.

        Returns None if nobody counts as present, ``inf`` while a presence
        entity is on, otherwise the time the last entity went off, as long as
        that is within the room's hold time.
        """
        hold = float(room.get(CONF_HOLD) or 0) * 60
        now = dt_util.utcnow()
        best: float | None = None
        for eid in room.get(CONF_PRESENCE) or []:
            state = self.hass.states.get(eid)
            if state is None:
                continue
            if state.state in PRESENCE_ON_STATES:
                return float("inf")
            if hold and state.state not in ("unavailable", "unknown"):
                age = (now - state.last_changed).total_seconds()
                if age <= hold:
                    ts = state.last_changed.timestamp()
                    best = ts if best is None else max(best, ts)
        return best

    def _room_occupied(self, room: dict[str, Any]) -> bool | None:
        """True/False if the room has presence entities, None if it has none.

        With a hold time, a room still counts as occupied for that many
        minutes after its presence entities went off.
        """
        if not room.get(CONF_PRESENCE):
            return None
        return self._room_recency(room) is not None

    def speakers_in_earshot(self, allowed: list[str] | None = None) -> list[str]:
        """Speakers of occupied rooms plus rooms without sensors.

        Falls back to all speakers when nobody is detected anywhere.
        """
        rooms = [
            r
            for r in self.rooms
            if r.get(CONF_SPEAKER) and (allowed is None or r[CONF_SPEAKER] in allowed)
        ]
        detected: list[str] = []
        unsensed: list[str] = []
        for room in rooms:
            occupied = self._room_occupied(room)
            if occupied:
                detected.append(room[CONF_SPEAKER])
            elif occupied is None:
                unsensed.append(room[CONF_SPEAKER])
        if detected:
            result = detected + unsensed
        else:
            result = [r[CONF_SPEAKER] for r in rooms]
        if allowed is not None:
            # speakers passed explicitly but not configured in any room
            known = {r[CONF_SPEAKER] for r in self.rooms}
            result += [s for s in allowed if s not in known]
        return list(dict.fromkeys(result))

    def in_quiet_hours(self, now: datetime | None = None) -> bool:
        now_t = (now or dt_util.now()).time()
        start = _parse_time(self.options.get(CONF_QUIET_START), DEFAULT_QUIET_START)
        end = _parse_time(self.options.get(CONF_QUIET_END), DEFAULT_QUIET_END)
        if start == end:
            return False
        if start < end:
            return start <= now_t < end
        return now_t >= start or now_t < end

    # -------------------------------------------------------------------- send

    async def async_send(
        self,
        title: str,
        message: str,
        data: dict[str, Any] | None = None,
        speakers: list[str] | None = None,
        ignore_quiet_hours: bool = False,
        actions: list[dict[str, str]] | None = None,
        priority: str = PRIORITY_NORMAL,
        tag: str | None = None,
        store: bool = True,
        remove_after: float | None = None,
        push_to: str | None = None,
        recipients: list[str] | None = None,
        announcement: str | None = None,
        reminder: bool = False,
        remind_every: float | None = None,
        click_url: str | None = None,
        context: Context | None = None,
        sender: dict[str, str] | None = None,
        remind_max: int | None = None,
    ) -> None:
        """Main entry point used by the presence_notify.send service.

        - emergency: push to everyone and announce on all speakers, also at
          night and when nobody is home; repeated until acknowledged
        - urgent: push to everyone right away, announce in earshot if someone
          is home (not during quiet hours)
        - normal: push/announce if someone is home, otherwise store
        - low: push only, and only if someone is home; otherwise dropped

        ``store=False`` (normal only): dropped instead of stored when nobody
        is home. ``remove_after`` (minutes, not for emergencies): the push is
        removed from all phones and the message from the store after that time.
        ``push_to`` (all/present/absent) and ``recipients`` (person entities)
        decide who gets the push (not for emergencies); announcements stay
        room based. ``announcement`` replaces "title: message" on the speakers.

        ``reminder`` (always normal): the push gets "Done" and "Remind me
        later". It is sent again after ``remind_every`` minutes (push and
        announcement): after "later", and on its own if nobody reacts, then at
        most ``remind_max`` times in a row. When nobody is home by then it is
        stored and goes on after the briefing. Done (by anyone) or
        presence_notify.clear with the tag ends it.

        ``click_url`` opens a dashboard (or any link) when the push is tapped.
        Every call is written to the archive with its sender (the automation
        or script behind ``context``) and what happened to it.
        """
        click_url = (click_url or "").strip()
        if click_url:
            data = dict(data or {})
            data.setdefault("url", click_url)  # iOS
            data.setdefault("clickAction", click_url)  # Android
        rem_entry: dict[str, Any] | None = None
        if reminder:
            priority = PRIORITY_NORMAL
            rem_entry = {
                "title": title,
                "message": message,
                "data": dict(data or {}),
                "actions": list(actions or []),
                "speakers": speakers,
                "ignore_quiet_hours": ignore_quiet_hours,
                "push_to": push_to,
                "recipients": recipients,
                "announcement": announcement,
                "interval": float(remind_every or DEFAULT_REMIND_EVERY),
                "max": DEFAULT_REMIND_MAX if remind_max is None else int(remind_max),
                "count": 0,  # snoozed
                "repeats": 0,  # sent again without a reaction
                "ts": dt_util.utcnow().timestamp(),
            }
        data = _with_actions(dict(data or {}), actions)
        tag = (tag or str(data.get("tag") or "")).strip() or None
        announcement = (announcement or "").strip() or None
        aid = self.archive.async_add(
            KIND_SEND,
            title,
            message,
            sender or await self.senders.async_resolve(context),
            priority=priority,
            tag=tag,
            reminder=True if reminder else None,
        )

        if priority == PRIORITY_EMERGENCY:
            if tag:
                data["tag"] = tag
            await self._async_emergency(title, message, data, speakers, tag, announcement, aid)
            return

        if (remove_after or reminder) and not tag:
            tag = f"{DOMAIN}_auto_{uuid.uuid4().hex[:10]}"
        if tag:
            data["tag"] = tag

        home = self.someone_home()
        if not home and priority == PRIORITY_LOW:
            _LOGGER.debug("Nobody home, low priority notification dropped: %s", title)
            self.archive.async_result(aid, dropped="nobody_home")
            return
        # Normal, nobody home: pushed only if push_to asks for the absent
        # (or all) explicitly; otherwise stored (or dropped with store=False).
        away_push = (
            priority == PRIORITY_NORMAL
            and not home
            and push_to in (PUSH_TO_ALL, PUSH_TO_ABSENT)
        )
        if priority == PRIORITY_NORMAL and not home and not store and not away_push:
            _LOGGER.debug("Nobody home, notification not stored: %s", title)
            self.archive.async_result(aid, dropped="not_stored")
            return
        if remove_after:
            await self._async_set_expiry(tag, float(remove_after))  # type: ignore[arg-type]
        if rem_entry is not None:
            # nobody home: stored, the time starts with the briefing
            data = await self._async_add_reminder(rem_entry, tag, data, start=home)  # type: ignore[arg-type]

        targets = self._push_targets(priority, push_to, recipients)

        if priority == PRIORITY_LOW:
            pushed = []
            if targets:
                pushed = await self._push(
                    title, message, _merge_push(LOW_PRIORITY_DATA, data), persons=targets, raw=True
                )
            self.archive.async_result(aid, pushed=pushed)
            return

        async def _nothing() -> list[str]:
            return []

        if priority == PRIORITY_URGENT:
            quiet = home and not ignore_quiet_hours and self.in_quiet_hours()
            pushed, announced = await asyncio.gather(
                self._push(title, message, _with_priority(data), persons=targets, raw=True)
                if targets
                else _nothing(),
                self._announce_to(
                    self.speakers_in_earshot(speakers),
                    self._ssml(title, message, announcement),
                    ignore_quiet_hours,
                )
                if home
                else _nothing(),
            )
            self.archive.async_result(
                aid, pushed=pushed, announced=announced, quiet_hours=quiet or None
            )
            return

        if not home:
            pushed = []
            if away_push and targets:
                pushed = await self._push(title, message, data, persons=targets)
            self.archive.async_result(aid, pushed=pushed, stored=bool(store) or None)
            if store:
                await self.async_store(title, message, data, tag, aid)
            return
        quiet = not ignore_quiet_hours and self.in_quiet_hours()
        announced, pushed = await asyncio.gather(
            self._announce_to(
                self.speakers_in_earshot(speakers),
                announcement or f"{title}: {message}",
                ignore_quiet_hours,
            ),
            self._push(title, message, data, persons=targets) if targets else _nothing(),
        )
        self.archive.async_result(
            aid, pushed=pushed, announced=announced, quiet_hours=quiet or None
        )

    def _push_targets(
        self, priority: str, push_to: str | None, recipients: list[str] | None
    ) -> list[dict[str, str]]:
        """Persons who get the push of a send call.

        Default: urgent to everyone, normal/low to the persons at home.
        ``recipients`` narrows the result down to these person entities.
        """
        mode = push_to or (PUSH_TO_ALL if priority == PRIORITY_URGENT else PUSH_TO_PRESENT)
        if mode == PUSH_TO_ALL:
            persons = list(self.persons)
        else:
            home = self.persons_home()
            if mode == PUSH_TO_PRESENT:
                persons = home
            else:
                persons = [p for p in self.persons if p not in home]
        if recipients:
            wanted = set(recipients)
            known = {p[CONF_PERSON] for p in self.persons}
            for unknown in wanted - known:
                _LOGGER.warning("Recipient %s is not set up in the integration", unknown)
            persons = [p for p in persons if p[CONF_PERSON] in wanted]
        return persons

    @staticmethod
    def _ssml(title: str, message: str, announcement: str | None = None) -> dict[str, str]:
        """Announcement with the title emphasized on Alexa, plain text elsewhere.

        A separate announcement text is emphasized as a whole.
        """
        if announcement:
            return {
                "plain": announcement,
                "ssml": f"<emphasis level='strong'>{_escape_ssml(announcement)}</emphasis>",
            }
        plain = f"{title}: {message}"
        ssml = (
            f"<emphasis level='strong'>{_escape_ssml(title)}</emphasis>: "
            f"{_escape_ssml(message)}"
        )
        return {"plain": plain, "ssml": ssml}

    async def async_remove(self, tag: str) -> None:
        """Remove a tagged notification everywhere (presence_notify.clear).

        Clears the push on all phones, drops it from the store (so it is not
        part of the briefing) and ends an emergency with the same tag.
        """
        tag = tag.strip()
        if not tag:
            return
        ended = [rid for rid, rem in self._reminders.items() if rem.get("tag") == tag]
        for rid in ended:
            self._reminders.pop(rid, None)
            if unsub := self._reminder_unsubs.pop(rid, None):
                unsub()
        if ended:
            await self._async_save()
        if self._expiries.pop(tag, None) is not None:
            if unsub := self._expiry_unsubs.pop(tag, None):
                unsub()
            await self._async_save()
        for emergency in list(self._emergencies.values()):
            if emergency["tag"] == tag and not emergency["done"].is_set():
                emergency["by"] = None
                emergency["done"].set()
        removed = [i for i in self.pending if i.get("tag") == tag]
        if removed:
            self.pending = [i for i in self.pending if i.get("tag") != tag]
            self._delete_snapshots(removed)
            self._archive_items(removed, cleared=dt_util.utcnow().isoformat())
            if not self.pending:
                self._stop_waiting()
            await self._async_save()
        await self._clear_push(tag, self.persons)

    # --------------------------------------------------------------- reminders

    def _reminder_push_data(self, rid: str, data: dict[str, Any], actions: list) -> dict[str, Any]:
        """Push data with "Done" / "Remind me later" in front of own buttons."""
        t = self.texts
        out = _with_actions(dict(data), actions)
        out["actions"] = [
            {"action": f"{REMINDER_DONE_PREFIX}{rid}", "title": t["remind_done"]},
            {"action": f"{REMINDER_LATER_PREFIX}{rid}", "title": t["remind_later"]},
        ] + list(out.get("actions") or [])
        return out

    async def _async_add_reminder(
        self, entry: dict[str, Any], tag: str, data: dict[str, Any], start: bool
    ) -> dict[str, Any]:
        # a new reminder with the same tag replaces the old one
        for old in [r for r, rem in self._reminders.items() if rem.get("tag") == tag]:
            self._reminders.pop(old, None)
            if unsub := self._reminder_unsubs.pop(old, None):
                unsub()
        rid = uuid.uuid4().hex[:10]
        entry["tag"] = tag
        entry["data"]["tag"] = tag
        self._reminders[rid] = entry
        if start:
            self._schedule_repeat(rid)
        await self._async_save()
        return self._reminder_push_data(rid, data, [])

    @callback
    def _handle_reminder_action(self, event: Event) -> None:
        action = str(event.data.get("action") or "")
        if action.startswith(REMINDER_DONE_PREFIX):
            rid = action[len(REMINDER_DONE_PREFIX):]
            if rem := self._reminders.get(rid):
                self.hass.async_create_task(self.async_remove(rem["tag"]))
        elif action.startswith(REMINDER_LATER_PREFIX):
            rid = action[len(REMINDER_LATER_PREFIX):]
            if rid in self._reminders:
                self.hass.async_create_task(self._async_snooze(rid))

    async def _async_snooze(self, rid: str) -> None:
        rem = self._reminders.get(rid)
        if rem is None:
            return
        rem["count"] = int(rem.get("count", 0)) + 1
        rem["repeats"] = 0
        rem["snoozed"] = True
        self._start_reminder(rid)
        await self._async_save()
        # gone from all phones until it is due again
        await self._clear_push(rem["tag"], self.persons)

    @callback
    def _start_reminder(self, rid: str) -> None:
        rem = self._reminders[rid]
        due = dt_util.utcnow().timestamp() + float(rem["interval"]) * 60
        rem["due"] = due
        self._schedule_reminder(rid, due)

    @callback
    def _schedule_repeat(self, rid: str) -> None:
        """Remind again on its own if nobody reacts, up to the maximum."""
        rem = self._reminders[rid]
        if int(rem.get("repeats", 0)) < int(rem.get("max", DEFAULT_REMIND_MAX)):
            self._start_reminder(rid)

    def _reminder_of(self, item: dict[str, Any]) -> str | None:
        """Id of the open reminder behind a stored message."""
        if not (tag := item.get("tag")):
            return None
        return next((r for r, rem in self._reminders.items() if rem.get("tag") == tag), None)

    @callback
    def _resume_reminders(self, items: list[dict[str, Any]]) -> None:
        """Stored reminders were delivered: their time starts now."""
        for item in items:
            rid = self._reminder_of(item)
            if rid and not self._reminders[rid].get("due"):
                self._reminders[rid]["repeats"] = 0
                self._schedule_repeat(rid)

    @callback
    def _end_reminders(self, items: list[dict[str, Any]]) -> None:
        """Stored reminders were deleted on purpose: do not remind again."""
        for item in items:
            if rid := self._reminder_of(item):
                self._reminders.pop(rid, None)
                if unsub := self._reminder_unsubs.pop(rid, None):
                    unsub()

    @callback
    def _schedule_reminder(self, rid: str, due: float) -> None:
        if unsub := self._reminder_unsubs.pop(rid, None):
            unsub()

        async def _due(_now: Any) -> None:
            self._reminder_unsubs.pop(rid, None)
            rem = self._reminders.get(rid)
            if rem is None or rem.get("due") != due:
                return
            rem.pop("due", None)
            await self._async_remind_again(rid)

        delay = max(0.0, due - dt_util.utcnow().timestamp())
        self._reminder_unsubs[rid] = async_call_later(self.hass, delay, _due)

    async def _async_remind_again(self, rid: str) -> None:
        """Send the reminder again as a normal notification (stored if nobody is home)."""
        rem = self._reminders[rid]
        snoozed = rem.pop("snoozed", False)
        if self.someone_home():
            if not snoozed:
                rem["repeats"] = int(rem.get("repeats", 0)) + 1
            self._schedule_repeat(rid)
        elif not snoozed and any(i.get("tag") == rem["tag"] for i in self.pending):
            # already waiting for the briefing, goes on from there
            await self._async_save()
            return
        suffix = self.texts["remind_count"].format(n=rem["count"]) if rem["count"] else ""
        message = rem["message"] + suffix
        announcement = rem.get("announcement")
        if announcement:
            announcement += suffix
        await self._async_save()
        await self.async_send(
            rem["title"],
            message,
            data=self._reminder_push_data(rid, rem["data"], rem.get("actions") or []),
            speakers=rem.get("speakers"),
            ignore_quiet_hours=bool(rem.get("ignore_quiet_hours")),
            tag=rem["tag"],
            push_to=rem.get("push_to"),
            recipients=rem.get("recipients"),
            announcement=announcement,
            sender={"name": self.texts["reminder_sender"], "entity_id": ""},
        )

    async def _async_set_expiry(self, tag: str, minutes: float) -> None:
        """Remove the tagged notification after ``minutes`` (survives restarts).

        Sending again with the same tag starts the time again.
        """
        due = dt_util.utcnow().timestamp() + minutes * 60
        self._expiries[tag] = due
        self._schedule_expiry(tag, due)
        await self._async_save()

    @callback
    def _schedule_expiry(self, tag: str, due: float) -> None:
        if unsub := self._expiry_unsubs.pop(tag, None):
            unsub()

        async def _expired(_now: Any) -> None:
            self._expiry_unsubs.pop(tag, None)
            if self._expiries.get(tag) == due:
                await self.async_remove(tag)

        delay = max(0.0, due - dt_util.utcnow().timestamp())
        self._expiry_unsubs[tag] = async_call_later(self.hass, delay, _expired)

    async def _clear_push(self, tag: str, persons: list[dict[str, str]]) -> None:
        for person in persons:
            await self._notify_person(
                person, "", "clear_notification", _with_priority({"tag": tag})
            )

    async def async_store(
        self,
        title: str,
        message: str,
        data: dict[str, Any],
        tag: str | None = None,
        archive_id: str | None = None,
    ) -> None:
        """Store a message.

        Without an image, identical title+message are merged and counted.
        With an image (e.g. a doorbell), every message keeps its own snapshot;
        only a repeat within the merge window (same person ringing twice) is merged.
        A message with a tag replaces a stored one with the same tag.
        """
        now = dt_util.now()
        now_str = now.strftime("%d.%m. %H:%M")
        has_image = bool((data or {}).get("image"))
        window = int(self.options.get(CONF_IMAGE_MERGE_SECONDS, DEFAULT_IMAGE_MERGE_SECONDS))

        merged: dict[str, Any] | None = None
        remaining: list[dict[str, Any]] = []
        replaced: list[dict[str, Any]] = []
        for item in self.pending:
            same = item.get("title") == title and item.get("message") == message
            if same and has_image:
                same = now.timestamp() - float(item.get("ts", 0)) <= window
            if tag and item.get("tag") != tag:
                same = False
            if same and merged is None:
                merged = item
            elif tag and item.get("tag") == tag:
                replaced.append(item)
            else:
                remaining.append(item)
        self._delete_snapshots(replaced)

        if merged is not None:
            if archive_id:
                merged["archive_ids"] = list(merged.get("archive_ids") or []) + [archive_id]
            merged["count"] = int(merged.get("count", 1)) + 1
            merged["time"] = now_str
            merged["ts"] = now.timestamp()
            # keep the first snapshot (shows who rang)
            if not has_image:
                merged["data"] = data
            remaining.append(merged)
        else:
            if has_image:
                data = await self._async_snapshot(data)
            new_item: dict[str, Any] = {
                "id": uuid.uuid4().hex[:12],
                "title": title,
                "message": message,
                "data": data,
                "time": now_str,
                "first": now_str,
                "ts": now.timestamp(),
                "count": 1,
            }
            if tag:
                new_item["tag"] = tag
            if archive_id:
                new_item["archive_ids"] = [archive_id]
            remaining.append(new_item)
        max_pending = int(self.options.get(CONF_MAX_PENDING, DEFAULT_MAX_PENDING))
        dropped = remaining[:-max_pending]
        self.pending = remaining[-max_pending:]
        self._delete_snapshots(dropped)
        self._archive_items(dropped, dropped="store_full")
        self._archive_items(replaced, replaced=True)
        await self._async_save()

    def _archive_items(self, items: list[dict[str, Any]], **result: Any) -> None:
        """Note a result on the archive entries of stored messages."""
        for item in items:
            for aid in item.get("archive_ids") or []:
                self.archive.async_result(aid, **result)

    # --------------------------------------------------------------- snapshots

    def _snapshot_dir(self) -> str:
        base = self.hass.config.media_dirs.get("local") or self.hass.config.path("media")
        return os.path.join(base, DOMAIN)

    async def _async_snapshot(self, data: dict[str, Any]) -> dict[str, Any]:
        """Replace a live camera image with a snapshot taken right now."""
        image = str(data.get("image", ""))
        if not image.startswith(CAMERA_PROXY_PREFIX):
            return data
        camera = image[len(CAMERA_PROXY_PREFIX):].split("?", 1)[0]
        folder = self._snapshot_dir()
        name = f"{uuid.uuid4().hex}.jpg"
        path = os.path.join(folder, name)
        if not self.hass.config.is_allowed_path(path):
            _LOGGER.warning("Snapshot folder %s is not allowed, keeping live camera image", folder)
            return data
        try:
            await self.hass.async_add_executor_job(partial(os.makedirs, folder, exist_ok=True))
            await self.hass.services.async_call(
                "camera", "snapshot", {"entity_id": camera, "filename": path}, blocking=True
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Snapshot of %s failed, keeping live image: %s", camera, err)
            return data
        media_rel = os.path.relpath(path, self.hass.config.media_dirs.get("local") or self.hass.config.path("media"))
        return {**data, "image": f"/media/local/{media_rel}", "_snapshot": path}

    def _cleanup_orphans(self) -> None:
        """Remove snapshot files that no stored message refers to (runs in executor)."""
        folder = self._snapshot_dir()
        if not os.path.isdir(folder):
            return
        keep = {(i.get("data") or {}).get("_snapshot") for i in self.pending}
        for name in os.listdir(folder):
            path = os.path.join(folder, name)
            if path not in keep and name.endswith(".jpg"):
                try:
                    os.remove(path)
                except OSError:
                    pass

    def _delete_snapshots(self, items: list[dict[str, Any]], delay: float = 0) -> None:
        files = [
            f for item in items if (f := (item.get("data") or {}).get("_snapshot"))
        ]
        if not files:
            return

        def _remove() -> None:
            for f in files:
                try:
                    os.remove(f)
                except OSError:
                    pass

        if delay:
            async def _later(_now: Any) -> None:
                await self.hass.async_add_executor_job(_remove)

            self._unsubs.append(async_call_later(self.hass, delay, _later))
        else:
            self.hass.async_add_executor_job(_remove)

    async def async_delete_pending(self, item_id: str) -> bool:
        """Delete one stored message without delivering it."""
        removed = [i for i in self.pending if i.get("id") == item_id]
        if not removed:
            return False
        self.pending = [i for i in self.pending if i.get("id") != item_id]
        self._end_reminders(removed)
        self._archive_items(removed, cleared=dt_util.utcnow().isoformat())
        self._delete_snapshots(removed)
        if not self.pending:
            self._stop_waiting()
        else:
            self._prepared = None
        await self._async_save()
        return True

    async def async_clear(self) -> None:
        self._end_reminders(self.pending)
        self._archive_items(self.pending, cleared=dt_util.utcnow().isoformat())
        self._delete_snapshots(self.pending)
        self.pending = []
        self._stop_waiting()
        await self._async_save()

    # ------------------------------------------------------------- arrival flow

    @callback
    def _handle_person_change(self, event: Event[EventStateChangedData]) -> None:
        was_home = self._someone_home
        self._someone_home = self.someone_home()
        if not was_home and self._someone_home and self.pending:
            self._start_waiting()
        elif was_home and not self._someone_home:
            # everybody left again: keep messages, stop waiting
            self._stop_waiting()

    @property
    def pet_mode(self) -> bool:
        return bool(self.options.get(CONF_PET_MODE) and self.options.get(CONF_ENTRY_DOORS))

    @property
    def wait_phase(self) -> str | None:
        if not self.waiting:
            return None
        return "motion" if self._armed else "door"

    @staticmethod
    def _is_door_open_event(old: str | None, new: str | None) -> bool:
        if new is None:
            return False
        if new == "on":  # binary_sensor door/opening
            return old != "on"
        if new in ("unlocked", "open", "opening", "unlocking"):  # lock
            return old not in ("unlocked", "open", "opening", "unlocking")
        return False

    @callback
    def _handle_door(self, event: Event[EventStateChangedData]) -> None:
        old = event.data["old_state"]
        new = event.data["new_state"]
        if not self._is_door_open_event(old.state if old else None, new.state if new else None):
            return
        self._last_door_open = dt_util.utcnow()
        if self.waiting and not self._armed:
            self._armed = True
            _LOGGER.debug("Entry door opened, motion in return rooms now counts")
            async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    def _door_opened_recently(self) -> bool:
        if self._last_door_open is None:
            return False
        window = int(self.options.get(CONF_DOOR_WINDOW, DEFAULT_DOOR_WINDOW)) * 60
        return (dt_util.utcnow() - self._last_door_open).total_seconds() <= window

    def _return_rooms(self) -> list[dict[str, Any]]:
        return [
            r for r in self.rooms if r.get(CONF_RETURN_ROOM) and r.get(CONF_PRESENCE)
        ]

    @callback
    def _start_waiting(self) -> None:
        self._stop_waiting()
        rooms = self._return_rooms()
        if not rooms:
            # nothing to wait for: deliver right away to speakers in earshot
            self.hass.async_create_task(self.async_deliver())
            return
        entity_to_room: dict[str, dict[str, Any]] = {}
        for room in rooms:
            for eid in room[CONF_PRESENCE]:
                entity_to_room.setdefault(eid, room)

        # pet mode: motion only counts after an entry door was opened
        self._armed = (not self.pet_mode) or self._door_opened_recently()

        @callback
        def _motion(event: Event[EventStateChangedData]) -> None:
            if not self._armed:
                return
            new = event.data["new_state"]
            old = event.data["old_state"]
            if new is None or new.state not in PRESENCE_ON_STATES:
                return
            if old is not None and old.state in PRESENCE_ON_STATES:
                return
            room = entity_to_room.get(event.data["entity_id"])
            self._stop_waiting(keep_prepared=True)
            speakers = [room[CONF_SPEAKER]] if room and room.get(CONF_SPEAKER) else None
            self.hass.async_create_task(self.async_deliver(speakers))

        self._wait_unsub = async_track_state_change_event(
            self.hass, list(entity_to_room), _motion
        )
        self.waiting = True
        if self.options.get(CONF_PUSH_ON_ARRIVAL, True):
            self.hass.async_create_task(self._async_push_on_arrival())
        _LOGGER.debug("Waiting for motion in %s", [r[CONF_ROOM_NAME] for r in rooms])
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    @callback
    def _stop_waiting(self, keep_prepared: bool = False) -> None:
        if not keep_prepared:
            self._prepared = None
        if self._wait_unsub:
            self._wait_unsub()
            self._wait_unsub = None
        self._armed = False
        if self.waiting:
            self.waiting = False
            async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    async def _compose(self, items: list[dict[str, Any]]) -> tuple[str, str, dict[str, Any]]:
        """Title, text and push data for a set of stored messages."""
        t = self.texts
        if len(items) == 1 and self._ai_single:
            # AI text for a single message too; keeps its image and buttons
            item = items[0]
            return f"🏠 {t['welcome']}", await self._briefing(items), item.get("data") or {}
        if len(items) == 1:
            item = items[0]
            message = item["message"]
            if int(item.get("count", 1)) > 1:
                message += " (" + t["times"].format(
                    n=item["count"], first=item.get("first", "")
                ) + ")"
            return f"🏠 {t['missed']}: {item['title']}", message, item.get("data") or {}
        return f"🏠 {t['welcome']}", await self._briefing(items), {}

    async def _push_items(
        self, items: list[dict[str, Any]], title: str, message: str, data: dict[str, Any]
    ) -> None:
        if len(items) == 1:
            await self._push(title, message, _clean_data(data))
            return
        # reminders get their own push, so "Done" / "Remind me later" are kept
        reminders = [i for i in items if self._reminder_of(i)]
        for item in reminders:
            await self._push(item["title"], item["message"], _clean_data(item.get("data")))
        with_image = [
            i for i in items if i not in reminders and (i.get("data") or {}).get("image")
        ]
        if len(with_image) == 1:
            # single picture: attach it to the briefing -> exactly one push
            await self._push(title, message, {"image": with_image[0]["data"]["image"]})
            return
        await self._push(title, message, data)
        if with_image and self.options.get(CONF_IMAGES_SEPARATE, True):
            for item in with_image:
                count = int(item.get("count", 1))
                text = item["message"]
                if count > 1:
                    text += " (" + self.texts["times_short"].format(n=count) + ")"
                await self._push(
                    f"{item['title']} · {item.get('time', '')}",
                    text,
                    {**_clean_data(item["data"]), "group": DOMAIN},
                )

    async def _async_push_on_arrival(self) -> None:
        """Push the briefing right away; the announcement waits for motion."""
        async with self._deliver_lock:
            items = list(self.pending)
            if not items or not self.waiting:
                return
            title, message, data = await self._compose(items)
            await self._push_items(items, title, message, data)
            self._prepared = (items, title, message)
            self._resume_reminders(items)
            await self._async_save()

    async def async_deliver(
        self, speakers: list[str] | None = None, only_ids: list[str] | None = None
    ) -> None:
        """Deliver pending messages as one briefing (ignores quiet hours).

        ``only_ids`` delivers just these stored messages (e.g. from the page);
        the others stay stored.
        """
        async with self._deliver_lock:
            if not self.pending:
                return
            if only_ids is not None:
                wanted = set(only_ids)
                items = [i for i in self.pending if i.get("id") in wanted]
                if not items:
                    return
                rest = [i for i in self.pending if i.get("id") not in wanted]
            else:
                items, rest = self.pending, []
            prepared = self._prepared if self._prepared and self._prepared[0] == items else None
            # take them out first so nothing new is lost or delivered twice
            self.pending = rest
            if not rest:
                self._stop_waiting()
            else:
                self._prepared = None
            await self._async_save()

            if speakers is None:
                speakers = self.speakers_in_earshot()

            if prepared:
                # push already went out on arrival
                _, title, message = prepared
                await self._announce_to(speakers, f"{title}: {message}", True)
            else:
                title, message, data = await self._compose(items)
                await asyncio.gather(
                    self._push_items(items, title, message, data),
                    self._announce_to(speakers, f"{title}: {message}", True),
                )

            self._resume_reminders(items)
            self._delete_snapshots(items, delay=SNAPSHOT_KEEP_SECONDS)
            self.last_delivery = dt_util.utcnow()
            self._archive_items(
                items,
                delivered=self.last_delivery.isoformat(),
                delivered_with=len(items),
                briefing_speakers=speakers,
            )
            await self._async_save()
            self.hass.bus.async_fire(
                EVENT_DELIVERED, {"count": len(items), "speakers": speakers}
            )

    # ---------------------------------------------------------------- briefing

    @property
    def _ai_single(self) -> bool:
        """AI briefing also for one message: needs an AI task, on by default."""
        return bool(self.options.get(CONF_AI_TASK)) and bool(
            self.options.get(CONF_AI_SINGLE, True)
        )

    def _fallback_text(self, items: list[dict[str, Any]]) -> str:
        t = self.texts
        parts = []
        for item in items:
            part = f"{item['title']}: {item['message']}"
            if int(item.get("count", 1)) > 1:
                part += " (" + t["times_short"].format(n=item["count"]) + ")"
            parts.append(part)
        return t["fallback"].format(n=len(items)) + ". ".join(parts) + "."

    async def _briefing(self, items: list[dict[str, Any]]) -> str:
        ai_entity = self.options.get(CONF_AI_TASK)
        if not ai_entity:
            return self._fallback_text(items)
        t = self.texts
        lines = []
        for item in items:
            line = f"- {item.get('time', '')} {item['title']}: {item['message']}"
            if int(item.get("count", 1)) > 1:
                line += t["item_repeat"].format(n=item["count"], first=item.get("first", ""))
            lines.append(line)
        instructions = t["prompt"].format(items="\n".join(lines))
        return await self._ai_text(ai_entity, instructions) or self._fallback_text(items)

    async def _ai_text(self, ai_entity: str, instructions: str) -> str | None:
        """Text from the AI task (two attempts), None if it fails."""
        for attempt in range(1, AI_ATTEMPTS + 1):
            try:
                async with asyncio.timeout(AI_TIMEOUT):
                    response = await self.hass.services.async_call(
                        "ai_task",
                        "generate_data",
                        {
                            "task_name": "Domestic Intelligence Service briefing",
                            "entity_id": ai_entity,
                            "instructions": instructions,
                        },
                        blocking=True,
                        return_response=True,
                    )
                text = str((response or {}).get("data") or "").strip()
                if text:
                    return text
            except Exception as err:  # noqa: BLE001 - any AI failure falls back
                _LOGGER.warning("AI briefing attempt %s failed: %s", attempt, err)
            if attempt < AI_ATTEMPTS:
                await asyncio.sleep(2)
        return None

    # ---------------------------------------------------------------- replay

    @property
    def replay_count(self) -> int:
        return int(self.options.get(CONF_REPLAY_COUNT, DEFAULT_REPLAY_COUNT))

    async def async_replay(
        self,
        count: int | None = None,
        speakers: list[str] | None = None,
        announce: bool = True,
    ) -> dict[str, Any]:
        """Briefing on demand: the last notifications again ("what's new?").

        Takes the newest ``count`` sent notifications from the archive (also
        those already delivered), summarized by the AI task if one is set,
        otherwise read out as a list. Announced on exactly ``speakers`` if
        given (e.g. the Echo that was asked), otherwise on the speakers in
        earshot – also during quiet hours, because someone asked for it.
        Returns the text, e.g. for an Assist answer.
        """
        t = self.texts
        count = int(count or self.replay_count)
        entries = self.archive.latest(count, (KIND_SEND,))
        if not entries:
            text = t["replay_none"]
        else:
            items = []
            for entry in entries:
                ts = dt_util.parse_datetime(entry.get("time") or "")
                when = dt_util.as_local(ts).strftime("%d.%m. %H:%M") if ts else ""
                items.append({"time": when, "title": entry["title"], "message": entry["message"]})
            text = None
            if ai_entity := self.options.get(CONF_AI_TASK):
                lines = [f"- {i['time']} {i['title']}: {i['message']}" for i in items]
                text = await self._ai_text(
                    ai_entity, t["replay_prompt"].format(items="\n".join(lines))
                )
            if not text:
                head = (
                    t["replay_fallback_one"]
                    if len(items) == 1
                    else t["replay_fallback"].format(n=len(items))
                )
                # newest first, as you would tell it
                text = head + ". ".join(
                    f"{i['title']}: {i['message']}" for i in reversed(items)
                ) + "."
        targets: list[str] = []
        if announce:
            # given speakers (e.g. the Echo that was asked) are used as they are
            chosen = list(dict.fromkeys(speakers)) if speakers else self.speakers_in_earshot()
            targets = await self._announce_to(chosen, text, True)
        return {"text": text, "count": len(entries), "speakers": targets}


    # -------------------------------------------------------------- emergency

    @property
    def emergency_active(self) -> bool:
        return any(not e["done"].is_set() for e in self._emergencies.values())

    def _name_for_user(self, user_id: str | None) -> str:
        if not user_id:
            return ""
        for state in self.hass.states.async_all("person"):
            if state.attributes.get("user_id") == user_id:
                return state.name
        return ""

    def _all_speakers(self, allowed: list[str] | None) -> list[str]:
        if allowed:
            return list(dict.fromkeys(allowed))
        return list(dict.fromkeys(r[CONF_SPEAKER] for r in self.rooms if r.get(CONF_SPEAKER)))

    def _volume_step(self, speaker: str) -> int:
        for room in self.rooms:
            if room.get(CONF_SPEAKER) == speaker:
                return int(room.get(CONF_EMERGENCY_STEP, DEFAULT_EMERGENCY_STEP) or 0)
        return 0

    def _is_alexa(self, speaker: str) -> bool:
        entry = er.async_get(self.hass).async_get(speaker)
        return bool(entry and entry.platform == "alexa_media")

    async def _alexa_command(self, speaker: str, text: str) -> None:
        await self.hass.services.async_call(
            "media_player",
            "play_media",
            {"entity_id": speaker, "media_content_type": "custom", "media_content_id": text},
            blocking=True,
        )

    async def _raise_volume(self, speakers: list[str]) -> dict[str, dict[str, Any]]:
        """Raise each speaker by its room's step (Alexa scale 0–10, max 10).

        Alexa speakers get a relative text command ("volume up by 3"), so the
        current volume does not need to be known. If it is known, the step is
        limited to what fits below 10, so lowering it again is exact.
        Other speakers are set absolutely and need a reported volume.
        Returns {speaker: info} for the speakers that were changed.
        """
        changed: dict[str, dict[str, Any]] = {}
        alexa_used = False
        for speaker in speakers:
            step = self._volume_step(speaker)
            if step <= 0:
                continue
            state = self.hass.states.get(speaker)
            old = state.attributes.get("volume_level") if state else None
            alexa = self._is_alexa(speaker)
            if old is not None:
                old_steps = round(float(old) * 10)
                step = min(step, 10 - old_steps)
                if step <= 0:
                    continue
            elif not alexa:
                continue
            try:
                if alexa:
                    await self._alexa_command(speaker, self.texts["vol_up"].format(n=step))
                    alexa_used = True
                    new = None if old is None else round(float(old) + step / 10, 2)
                    changed[speaker] = {"alexa": True, "step": step, "new": new}
                else:
                    new = round(float(old) + step / 10, 2)
                    await self.hass.services.async_call(
                        "media_player",
                        "volume_set",
                        {"entity_id": speaker, "volume_level": new},
                        blocking=True,
                    )
                    changed[speaker] = {"alexa": False, "old": float(old), "new": new}
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Raising the volume of %s failed: %s", speaker, err)
        settle = ALEXA_VOLUME_SETTLE_SECONDS if alexa_used else VOLUME_SETTLE_SECONDS
        if changed and settle:
            await asyncio.sleep(settle)
        return changed

    async def _restore_volume(self, changed: dict[str, dict[str, Any]]) -> None:
        for speaker, info in changed.items():
            state = self.hass.states.get(speaker)
            current = state.attributes.get("volume_level") if state else None
            new = info.get("new")
            if current is not None and new is not None and abs(float(current) - new) > 0.011:
                continue  # changed by hand in the meantime: leave it
            try:
                if info["alexa"]:
                    await self._alexa_command(
                        speaker, self.texts["vol_down"].format(n=info["step"])
                    )
                else:
                    await self.hass.services.async_call(
                        "media_player",
                        "volume_set",
                        {"entity_id": speaker, "volume_level": info["old"]},
                        blocking=True,
                    )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Restoring the volume of %s failed: %s", speaker, err)

    async def _async_emergency(
        self,
        title: str,
        message: str,
        data: dict[str, Any],
        speakers: list[str] | None,
        tag: str | None,
        announcement: str | None = None,
        archive_id: str | None = None,
    ) -> None:
        """Push right away; announcement and repetitions in the background."""
        t = self.texts
        eid = uuid.uuid4().hex[:10]
        tag = tag or f"{DOMAIN}_emergency_{eid}"
        ack_action = f"PN_ACK_{eid}"
        alexa_id = f"{DOMAIN}_emergency_{eid}"
        push_data = _merge_push(EMERGENCY_DATA, {**data, "tag": tag})
        push_data["actions"] = [{"action": ack_action, "title": t["seen"]}] + list(
            push_data.get("actions") or []
        )
        emergency: dict[str, Any] = {
            "tag": tag,
            "done": asyncio.Event(),
            "by": None,
            "acked": False,
        }

        @callback
        def _ack(by: str) -> None:
            if emergency["done"].is_set():
                return
            emergency["by"] = by
            emergency["acked"] = True
            emergency["done"].set()

        emergency["ack"] = _ack

        @callback
        def _on_push(event: Event) -> None:
            if event.data.get("action") == ack_action:
                _ack(self._name_for_user(event.context.user_id))

        @callback
        def _on_alexa(event: Event) -> None:
            # "No" counts as no answer: the emergency goes on
            if (
                event.data.get("event_id") != alexa_id
                or event.data.get("event_response_type") != "ResponseYes"
            ):
                return
            if not emergency["done"].is_set():
                _ack("Alexa")
                return
            # late "yes" after it was acknowledged or solved another way
            speaker = emergency.get("alexa_speaker")
            if not speaker or emergency["by"] == "Alexa":
                return
            if emergency["acked"]:
                text = (
                    t["late_acked"].format(who=emergency["by"])
                    if emergency["by"]
                    else t["late_acked_anon"]
                )
            else:
                text = t["late_fixed"]
            self.hass.async_create_task(self._alexa_say(speaker, text))

        push_unsub = self.hass.bus.async_listen("mobile_app_notification_action", _on_push)
        alexa_unsub = self.hass.bus.async_listen("alexa_actionable_notification", _on_alexa)
        self._emergencies[eid] = emergency
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

        async def _round(push: bool = True) -> None:
            if push:
                await self._push(title, message, push_data, persons=self.persons, raw=True)
            if emergency["done"].is_set():
                return
            targets = self._all_speakers(speakers)
            changed = await self._raise_volume(targets)
            text = self._ssml(title, message, announcement)
            if not emergency["done"].is_set():
                announced = await self._announce_to(targets, text, True)
                emergency["announced"] = list(
                    dict.fromkeys(emergency.get("announced", []) + announced)
                )
                emergency["rounds"] = emergency.get("rounds", 0) + 1
            if changed:
                await asyncio.sleep(_announce_seconds(text["plain"]))
                await self._restore_volume(changed)
            # acknowledged in the meantime (e.g. "Seen" in the push): no question
            if not emergency["done"].is_set():
                if asked := await self._ask_heard(alexa_id, speakers):
                    emergency["alexa_speaker"] = asked
                    emergency["asked_at"] = self.hass.loop.time()

        async def _repeat() -> None:
            interval = float(
                self.options.get(CONF_EMERGENCY_INTERVAL, DEFAULT_EMERGENCY_INTERVAL)
            ) * 60
            repeats = int(self.options.get(CONF_EMERGENCY_REPEATS, DEFAULT_EMERGENCY_REPEATS))
            try:
                await _round(push=False)  # first announcement
                for _ in range(repeats):
                    try:
                        async with asyncio.timeout(interval):
                            await emergency["done"].wait()
                    except TimeoutError:
                        await _round()
                    if emergency["done"].is_set():
                        break
                if not emergency["done"].is_set():
                    # last repetition sent: still give time to acknowledge it
                    try:
                        async with asyncio.timeout(interval):
                            await emergency["done"].wait()
                    except TimeoutError:
                        pass
            finally:
                push_unsub()
                self._linger(alexa_unsub, emergency.get("asked_at"))
                self._emergencies.pop(eid, None)
                async_dispatcher_send(self.hass, SIGNAL_UPDATE)
                self.archive.async_result(
                    archive_id,
                    announced=emergency.get("announced") or [],
                    rounds=emergency.get("rounds", 0),
                    acknowledged_by=(emergency["by"] or "?") if emergency["acked"] else None,
                    cleared=dt_util.utcnow().isoformat()
                    if emergency["done"].is_set() and not emergency["acked"]
                    else None,
                )
            if emergency["acked"]:
                await self._after_ack(title, tag, emergency["by"] or "")
                if emergency["by"] == "Alexa" and emergency.get("alexa_speaker"):
                    await self._alexa_say(emergency["alexa_speaker"], self.texts["heard_ok"])

        # the push goes out before the service call returns; announcement,
        # volume and repetitions run in the background
        pushed = await self._push(title, message, push_data, persons=self.persons, raw=True)
        self.archive.async_result(archive_id, pushed=pushed)
        emergency["task"] = self.entry.async_create_background_task(
            self.hass, _repeat(), f"{DOMAIN} emergency {eid}"
        )

    async def _ask_heard(self, alexa_id: str, speakers: list[str] | None) -> str | None:
        """Alexa asks "Did you hear that?" in the room where someone is detected.

        Returns the speaker that was asked.
        """
        script = self.options.get(CONF_ASK_SCRIPT)
        if not (self.options.get(CONF_ASK_ALEXA) and script):
            return None
        speaker = self._detected_speaker(speakers)
        if not speaker:
            return None
        try:
            await self.hass.services.async_call(
                "script",
                "turn_on",
                {
                    "entity_id": script,
                    "variables": {
                        "text": self.texts["heard"],
                        "event_id": alexa_id,
                        "alexa_device": speaker,
                        "suppress_confirmation": "true",
                    },
                },
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Alexa emergency question via %s failed: %s", script, err)
            return None
        return speaker

    @callback
    def _linger(self, unsub: Callable[[], None], asked_at: float | None) -> None:
        """Stop listening now, or ALEXA_LATE_SECONDS after Alexa asked."""
        remaining = (
            ALEXA_LATE_SECONDS - (self.hass.loop.time() - asked_at) if asked_at else 0
        )
        if remaining <= 0:
            unsub()
            return
        done = False

        def _once() -> None:
            nonlocal done
            if not done:
                done = True
                unsub()

        handle = self.hass.loop.call_later(remaining, _once)
        self._unsubs.append(handle.cancel)
        self._unsubs.append(_once)

    async def _alexa_say(self, speaker: str, text: str) -> None:
        try:
            await self.hass.services.async_call(
                "notify",
                "alexa_media",
                {"message": _NON_LATIN1.sub("", text), "target": [speaker], "data": {"type": "tts"}},
                blocking=True,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Alexa confirmation failed: %s", err)

    async def _after_ack(self, title: str, tag: str, by: str) -> None:
        """Remove the emergency push everywhere and tell the others."""
        t = self.texts
        await self._clear_push(tag, self.persons)
        if by == "Alexa":
            info = t["acked_alexa"]
        elif by:
            info = t["acked"].format(who=by)
        else:
            info = t["acked_anon"]
        for person in self.persons:
            if by and self._person_name(person[CONF_PERSON]) == by:
                continue
            await self._notify_person(
                person, title, info, _with_priority({"tag": f"{tag}_ack"})
            )

    @callback
    def async_acknowledge(self, user_id: str | None = None) -> None:
        """Acknowledge all running emergencies (button entity)."""
        name = self._name_for_user(user_id)
        for emergency in list(self._emergencies.values()):
            emergency["ack"](name)

    # -------------------------------------------------------------------- ask

    def _detected_speaker(self, allowed: list[str] | None) -> str | None:
        """Speaker of the room with the most recent detection (no fallback).

        A room where someone is detected right now wins over one that only
        counts as occupied because of its hold time.
        """
        best: tuple[float, str] | None = None
        for room in self.rooms:
            speaker = room.get(CONF_SPEAKER)
            if not speaker or (allowed is not None and speaker not in allowed):
                continue
            if not room.get(CONF_PRESENCE):
                continue
            recency = self._room_recency(room)
            if recency is not None and (best is None or recency > best[0]):
                best = (recency, speaker)
        return best[1] if best else None

    def _person_name(self, entity_id: str) -> str:
        state = self.hass.states.get(entity_id)
        return state.name if state else entity_id

    async def async_ask(
        self,
        title: str,
        question: str,
        timeout_min: float = 15,
        text_yes: str | None = None,
        text_no: str | None = None,
        speakers: list[str] | None = None,
        answer_type: str = ANSWER_YES_NO,
        options: list[str] | None = None,
        text_answer: str | None = None,
        context: Context | None = None,
    ) -> dict[str, Any]:
        """Ask by push (and Alexa if enabled). First answer wins.

        ``answer_type``: yes_no (default), choice (one of ``options``),
        number or text. Returns {"answer": "yes"|"no"|"answered"|"timeout",
        "value": <yes/no, option, number or text, None on timeout>,
        "by": <name or "Alexa" or "">}.
        """
        t = self.texts
        kind_of = answer_type or ANSWER_YES_NO
        opts = [str(o).strip() for o in (options or []) if str(o).strip()]
        ask_id = uuid.uuid4().hex[:10]
        tag = f"{DOMAIN}_ask_{ask_id}"
        a_yes, a_no, a_fwd = f"PN_YES_{ask_id}", f"PN_NO_{ask_id}", f"PN_FWD_{ask_id}"
        a_reply = f"PN_REPLY_{ask_id}"
        a_opts = [f"PN_OPT{i}_{ask_id}" for i in range(len(opts))]

        home = self.persons_home() if self.someone_home() else []
        forwarded_to: list[dict[str, str]] = []
        if home:
            asked = list(home)
            can_forward = False
        else:
            asked = self.persons[:1]
            can_forward = len(self.persons) > 1
        others = [p for p in self.persons if p not in asked]
        aid = self.archive.async_add(
            KIND_ASK,
            title,
            question,
            await self.senders.async_resolve(context),
            answer_type=kind_of,
            options=opts,
        )

        def _option_buttons(with_forward: bool) -> bool:
            # Android shows at most three buttons
            return kind_of == ANSWER_CHOICE and len(opts) + (1 if with_forward else 0) <= 3

        def _actions(with_forward: bool) -> list[dict[str, str]]:
            if kind_of == ANSWER_YES_NO:
                acts = [{"action": a_yes, "title": t["yes"]}, {"action": a_no, "title": t["no"]}]
            elif _option_buttons(with_forward):
                acts = [{"action": a, "title": o} for a, o in zip(a_opts, opts)]
            else:
                acts = [
                    {
                        "action": a_reply,
                        "title": t["reply"],
                        "behavior": "textInput",
                        "textInputButtonTitle": t["send"],
                        "textInputPlaceholder": t[f"placeholder_{kind_of}"],
                    }
                ]
            if with_forward:
                acts.append({"action": a_fwd, "title": t["forward"]})
            return acts

        def _message(message: str, with_forward: bool) -> str:
            if kind_of == ANSWER_CHOICE and not _option_buttons(with_forward):
                return f"{message}\n{t['options'].format(options=', '.join(opts))}"
            return message

        async def _push_to(persons: list[dict[str, str]], message: str, with_forward: bool) -> None:
            data = _with_priority({"tag": tag, "actions": _actions(with_forward)})
            for person in persons:
                await self._notify_person(person, title, _message(message, with_forward), data)

        def _interpret(raw: Any) -> Any:
            """Value of an open answer, None if it does not fit."""
            if kind_of == ANSWER_CHOICE:
                return _match_option(raw, opts)
            if kind_of == ANSWER_NUMBER:
                return _parse_number(raw)
            text = str(raw).strip() if raw is not None else ""
            return text or None

        def _fmt(value: Any) -> str:
            if isinstance(value, float):
                return str(value).replace(".", t["decimal"])
            return str(value)

        answer: asyncio.Future[tuple[str, Any, str]] = self.hass.loop.create_future()

        def _user_id(event: Event) -> str | None:
            return event.context.user_id

        def _name_from_context(event: Event) -> str:
            user_id = _user_id(event)
            for state in self.hass.states.async_all("person"):
                if user_id and state.attributes.get("user_id") == user_id:
                    return state.name
            return ""

        def _sender(event: Event) -> list[dict[str, str]]:
            user_id = _user_id(event)
            for person in asked + forwarded_to:
                state = self.hass.states.get(person[CONF_PERSON])
                if user_id and state and state.attributes.get("user_id") == user_id:
                    return [person]
            return asked + forwarded_to

        @callback
        def _on_push(event: Event) -> None:
            action = event.data.get("action")
            if answer.done():
                return
            if kind_of == ANSWER_YES_NO and action in (a_yes, a_no):
                result = "yes" if action == a_yes else "no"
                answer.set_result((result, result, _name_from_context(event)))
            elif action in a_opts:
                answer.set_result(("answered", opts[a_opts.index(action)], _name_from_context(event)))
            elif action == a_reply:
                value = _interpret(event.data.get("reply_text"))
                if value is not None:
                    answer.set_result(("answered", value, _name_from_context(event)))
                    return
                # did not fit: ask the sender again with a hint
                hint = (
                    t["hint_choice"].format(options=", ".join(opts))
                    if kind_of == ANSWER_CHOICE
                    else t["hint_number"]
                )
                again = _sender(event)
                self.hass.async_create_task(
                    _push_to(again, f"{question}\n{hint}", can_forward and not forwarded_to)
                )
            elif action == a_fwd and others and not forwarded_to:
                forwarded_to.extend(others)
                name = _name_from_context(event) or self._person_name(asked[0][CONF_PERSON])
                self.hass.async_create_task(
                    _push_to(others, f"{question} {t['forwarded'].format(name=name)}", False)
                )

        alexa_retries = [0]

        @callback
        def _on_alexa(event: Event) -> None:
            if event.data.get("event_id") != tag:
                return
            kind = event.data.get("event_response_type")
            _LOGGER.debug(
                "Alexa answer for %s: type=%s value=%r",
                tag,
                kind,
                event.data.get("event_response"),
            )
            if not kind or kind == "ResponseNone":
                return
            if answer.done():
                # late Alexa answer after someone answered by push
                result, value, by = answer.result()
                if result == "timeout" or by == "Alexa" or not alexa_speaker:
                    return
                if kind_of == ANSWER_YES_NO:
                    if kind not in ("ResponseYes", "ResponseNo"):
                        return
                    res = t["result_yes_cap"] if result == "yes" else t["result_no_cap"]
                    text = (
                        t["late_decided"].format(who=by, result=res)
                        if by
                        else t["late_decided_anon"].format(result=res)
                    )
                else:
                    text = (
                        t["late_answered"].format(who=by, value=_fmt(value))
                        if by
                        else t["late_answered_anon"].format(value=_fmt(value))
                    )
                self.hass.async_create_task(self._alexa_say(alexa_speaker, text))
                return
            if kind_of == ANSWER_YES_NO:
                if kind not in ("ResponseYes", "ResponseNo"):
                    return
                result = "yes" if kind == "ResponseYes" else "no"
                answer.set_result((result, result, "Alexa"))
                return
            raw = event.data.get("event_response")
            if kind in ("ResponseYes", "ResponseNo"):
                raw = t["yes"] if kind == "ResponseYes" else t["no"]
            if kind in _DATE_TYPES:
                # The skill turns e.g. "twenty degrees" into today's date:
                # never read a number from that, show dates as readable text
                raw = None if kind_of == ANSWER_NUMBER else (_format_datetime(raw) or raw)
            value = _interpret(raw)
            if value is not None:
                answer.set_result(("answered", value, "Alexa"))
                return
            # not understood: Alexa asks once more
            if alexa_speaker and alexa_retries[0] < 1:
                alexa_retries[0] += 1
                hint = t["not_understood_number"] if kind_of == ANSWER_NUMBER else t["not_understood"]
                self.hass.async_create_task(_alexa_ask(f"{hint} {question}"))

        alexa_speaker: str | None = None
        asked_at: float | None = None

        async def _alexa_ask(text: str) -> None:
            nonlocal alexa_speaker, asked_at
            script = self.options.get(CONF_ASK_SCRIPT)
            if not script or not alexa_speaker:
                return
            try:
                await self.hass.services.async_call(
                    "script",
                    "turn_on",
                    {
                        "entity_id": script,
                        "variables": {
                            "text": text,
                            "event_id": tag,
                            "alexa_device": alexa_speaker,
                            "suppress_confirmation": "true",
                        },
                    },
                    blocking=True,
                )
                asked_at = self.hass.loop.time()
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Alexa question via %s failed: %s", script, err)
                alexa_speaker = None

        push_unsub = self.hass.bus.async_listen("mobile_app_notification_action", _on_push)
        alexa_unsub = self.hass.bus.async_listen("alexa_actionable_notification", _on_alexa)

        await _push_to(asked, question, can_forward)

        if (
            self.options.get(CONF_ASK_ALEXA)
            and self.options.get(CONF_ASK_SCRIPT)
            and home
            and not self.in_quiet_hours()
        ):
            alexa_speaker = self._detected_speaker(speakers)
            await _alexa_ask(question)

        try:
            async with asyncio.timeout(max(float(timeout_min), 0.05) * 60):
                result, value, by = await answer
        except TimeoutError:
            result, value, by = "timeout", None, ""
        finally:
            push_unsub()
            # keep listening a little for a late Alexa answer (only if decided)
            self._linger(alexa_unsub, asked_at if answer.done() else None)

        # remove the question everywhere
        for person in asked + forwarded_to:
            await self._notify_person(
                person, "", "clear_notification", _with_priority({"tag": tag})
            )

        # Alexa confirms its own question
        if by == "Alexa" and alexa_speaker:
            if kind_of == ANSWER_YES_NO:
                reply = (text_yes or t["ok_yes"]) if result == "yes" else (text_no or t["ok_no"])
            else:
                reply = (text_answer or t["ok_answer"]).replace("{value}", _fmt(value))
            try:
                await self.hass.services.async_call(
                    "notify",
                    "alexa_media",
                    {"message": _NON_LATIN1.sub("", reply), "target": [alexa_speaker], "data": {"type": "tts"}},
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Alexa confirmation failed: %s", err)

        # tell the others who answered, when several people were asked
        if result != "timeout" and len(asked + forwarded_to) > 1:
            if kind_of == ANSWER_YES_NO:
                res = t["result_yes"] if result == "yes" else t["result_no"]
                info = (
                    t["decided_alexa"].format(result=res)
                    if by == "Alexa"
                    else t["decided"].format(who=by or "?", result=res)
                )
            else:
                info = (
                    t["answered_alexa"].format(value=_fmt(value))
                    if by == "Alexa"
                    else t["answered"].format(who=by or "?", value=_fmt(value))
                )
            for person in asked + forwarded_to:
                if by and self._person_name(person[CONF_PERSON]) == by:
                    continue
                await self._notify_person(
                    person, title, info, _with_priority({"tag": f"{tag}_info"})
                )

        self.archive.async_result(
            aid,
            asked=[self._person_name(p[CONF_PERSON]) for p in asked],
            forwarded_to=[self._person_name(p[CONF_PERSON]) for p in forwarded_to],
            alexa_speaker=alexa_speaker,
            answer=result,
            value=value,
            by=by or None,
            via=("alexa" if by == "Alexa" else "push") if result != "timeout" else None,
        )
        return {"answer": result, "value": value, "by": by}

    async def _notify_person(
        self, person: dict[str, str], title: str, message: str, data: dict[str, Any]
    ) -> None:
        domain, _, name = person.get(CONF_NOTIFY, "").partition(".")
        if domain != "notify" or not name:
            return
        payload: dict[str, Any] = {"message": message, "data": data}
        if title:
            payload["title"] = title
        try:
            await self.hass.services.async_call("notify", name, payload, blocking=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Push via notify.%s failed: %s", name, err)

    # ----------------------------------------------------------- push/announce

    async def _push(
        self,
        title: str,
        message: str,
        data: dict[str, Any],
        persons: list[dict[str, str]] | None = None,
        raw: bool = False,
    ) -> list[str]:
        """Push to the persons at home (or the given persons).

        ``raw`` sends the data as given (priority already applied), otherwise
        the general "high priority" setting decides. Returns the names of the
        persons the push went to.
        """
        sent: list[str] = []
        extras = data if isinstance(data, dict) else {}
        if raw or not self.options.get(CONF_HIGH_PRIORITY, True):
            payload_data = extras
        else:
            payload_data = _with_priority(extras)
        for person in self.persons_home() if persons is None else persons:
            service = person.get(CONF_NOTIFY, "")
            domain, _, name = service.partition(".")
            if domain != "notify" or not name:
                _LOGGER.warning("Invalid notify service for %s: %s", person[CONF_PERSON], service)
                continue
            try:
                await self.hass.services.async_call(
                    "notify",
                    name,
                    {"title": title, "message": message, "data": payload_data},
                    blocking=True,
                )
                sent.append(self._person_name(person[CONF_PERSON]))
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("Push via %s failed: %s", service, err)
        return sent

    async def _announce_to(
        self, speakers: list[str], text: str | dict[str, str], ignore_quiet_hours: bool
    ) -> list[str]:
        """Announce on the speakers; returns the speakers that were reached.

        ``text`` is plain text or {"plain": ..., "ssml": ...}; Alexa speakers
        get the SSML version, other speakers the plain one.
        """
        done: list[str] = []
        if not speakers:
            return done
        if not ignore_quiet_hours and self.in_quiet_hours():
            _LOGGER.debug("Quiet hours, announcement skipped")
            return done
        if isinstance(text, dict):
            plain, alexa_text, alexa_data = text["plain"], text["ssml"], {
                "type": "announce",
                "method": "speak",
            }
        else:
            plain, alexa_text, alexa_data = text, text, {"type": "announce"}
        text = plain
        ent_reg = er.async_get(self.hass)
        alexa = []
        other = []
        for speaker in speakers:
            entry = ent_reg.async_get(speaker)
            if entry and entry.platform == "alexa_media":
                alexa.append(speaker)
            else:
                other.append(speaker)

        if alexa:
            try:
                await self.hass.services.async_call(
                    "notify",
                    "alexa_media",
                    {
                        "message": _NON_LATIN1.sub("", alexa_text).strip(),
                        "target": alexa,
                        "data": alexa_data,
                    },
                    blocking=True,
                )
                done.extend(alexa)
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("Alexa announcement failed: %s", err)

        if other:
            tts_entity = self.options.get(CONF_TTS_ENTITY)
            if not tts_entity:
                _LOGGER.warning(
                    "No TTS entity configured, cannot announce on %s", other
                )
                return done
            try:
                await self.hass.services.async_call(
                    "tts",
                    "speak",
                    {
                        "entity_id": tts_entity,
                        "media_player_entity_id": other,
                        "message": text,
                    },
                    blocking=True,
                )
                done.extend(other)
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("TTS announcement failed: %s", err)
        return done
