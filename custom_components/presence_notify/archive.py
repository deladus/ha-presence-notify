"""Notification archive: what was sent, by whom, and what happened to it."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any
import uuid

from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ARCHIVE_MAX_DAYS,
    ARCHIVE_STORAGE_KEY,
    DEFAULT_ARCHIVE_MAX,
    SIGNAL_UPDATE,
    STORAGE_VERSION,
)

SAVE_DELAY = 5
SENDER_CACHE = 500


class SenderTracker:
    """Remembers which automation or script started a context.

    Automations and scripts fire ``automation_triggered`` / ``script_started``
    with the context their actions run in, so a service call made by them can
    be traced back without any extra field in the automation.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._by_context: OrderedDict[str, dict[str, str]] = OrderedDict()

    @callback
    def async_start(self) -> list[Callable[[], None]]:
        return [
            self.hass.bus.async_listen("automation_triggered", self._remember),
            self.hass.bus.async_listen("script_started", self._remember),
        ]

    @callback
    def _remember(self, event: Event) -> None:
        entity_id = event.data.get("entity_id") or ""
        name = event.data.get("name") or entity_id
        if not entity_id and not name:
            return
        self._by_context[event.context.id] = {"name": str(name), "entity_id": str(entity_id)}
        self._by_context.move_to_end(event.context.id)
        while len(self._by_context) > SENDER_CACHE:
            self._by_context.popitem(last=False)

    async def async_resolve(self, context: Context | None) -> dict[str, str] | None:
        """Automation/script behind a context (own id first, then the parent).

        A call from the UI or the API gives the person of that user, or the
        name of the user account when no person is linked to it.
        """
        if context is None:
            return None
        sender = self._by_context.get(context.id)
        if sender is None and context.parent_id:
            sender = self._by_context.get(context.parent_id)
        if sender is not None:
            return dict(sender)
        if context.user_id:
            name = await self._user_name(context.user_id)
            return {"name": name, "entity_id": "", "user_id": context.user_id}
        return None

    async def _user_name(self, user_id: str) -> str:
        for state in self.hass.states.async_all("person"):
            if state.attributes.get("user_id") == user_id:
                return state.name
        user = await self.hass.auth.async_get_user(user_id)
        if user is not None and user.name:
            return user.name
        return user_id


class Archive:
    """Bounded list of archive entries, oldest first, kept in its own file."""

    def __init__(self, hass: HomeAssistant, max_entries: Callable[[], int]) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, ARCHIVE_STORAGE_KEY)
        self._max_entries = max_entries
        self.entries: list[dict[str, Any]] = []
        self._index: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        self.entries = list(stored.get("entries") or [])
        self._prune()

    async def async_flush(self) -> None:
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"entries": self.entries}

    @callback
    def _changed(self) -> None:
        self._store.async_delay_save(self._data, SAVE_DELAY)
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    def _prune(self) -> None:
        oldest = dt_util.utcnow() - timedelta(days=ARCHIVE_MAX_DAYS)
        kept = []
        for entry in self.entries:
            ts = dt_util.parse_datetime(entry.get("time") or "")
            if ts is None or ts >= oldest:
                kept.append(entry)
        limit = max(int(self._max_entries() or DEFAULT_ARCHIVE_MAX), 1)
        self.entries = kept[-limit:]
        self._index = {e["id"]: e for e in self.entries if "id" in e}

    @callback
    def async_add(
        self,
        kind: str,
        title: str,
        message: str,
        sender: dict[str, str] | None,
        **extra: Any,
    ) -> str:
        """New entry; returns its id for later result updates."""
        entry_id = uuid.uuid4().hex[:12]
        entry: dict[str, Any] = {
            "id": entry_id,
            "time": dt_util.utcnow().isoformat(),
            "kind": kind,
            "title": title,
            "message": message,
            "sender": sender,
            "result": {},
            **{k: v for k, v in extra.items() if v not in (None, "", [], {})},
        }
        self.entries.append(entry)
        self._prune()
        self._changed()
        return entry_id

    @callback
    def async_result(self, entry_id: str | None, **result: Any) -> None:
        """Add or change result fields of an entry (ignored if it is gone)."""
        if not entry_id:
            return
        entry = self._index.get(entry_id)
        if entry is None:
            return
        entry.setdefault("result", {}).update(
            {k: v for k, v in result.items() if v is not None}
        )
        self._changed()

    @callback
    def async_clear(self) -> None:
        self.entries = []
        self._index = {}
        self._changed()

    def latest(self, count: int, kinds: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
        """The newest ``count`` entries (oldest of them first)."""
        items = [e for e in self.entries if kinds is None or e.get("kind") in kinds]
        return items[-count:] if count > 0 else []

    def query(
        self,
        sender: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int | None = None,
        kinds: tuple[str, ...] | None = None,
    ) -> list[dict[str, Any]]:
        """Entries matching the filters, newest first.

        ``sender`` matches the name or entity id of the automation/script
        (case-insensitive, part of it is enough).
        """
        wanted = (sender or "").strip().lower()
        result = []
        for entry in reversed(self.entries):
            if kinds is not None and entry.get("kind") not in kinds:
                continue
            ts = dt_util.parse_datetime(entry.get("time") or "")
            if since is not None and (ts is None or ts < dt_util.as_utc(since)):
                continue
            if until is not None and (ts is None or ts > dt_util.as_utc(until)):
                continue
            if wanted:
                info = entry.get("sender") or {}
                haystack = f"{info.get('name', '')} {info.get('entity_id', '')}".lower()
                if wanted not in haystack:
                    continue
            result.append(entry)
            if limit and len(result) >= limit:
                break
        return result
