/*
 * Domestic Intelligence Service – sidebar page.
 * Archive, stored notifications and settings. Plain web component, no build step.
 */

const TEXTS = {
  de: {
    title: "Heimischer Nachrichtendienst",
    tab_archive: "Archiv",
    tab_pending: "Gespeichert",
    tab_settings: "Einstellungen",
    search: "Suchen …",
    all_kinds: "Alle Arten",
    kind_send: "Nachrichten",
    kind_ask: "Fragen",
    all_senders: "Alle Absender",
    period_all: "Gesamter Zeitraum",
    period_today: "Heute",
    period_7: "Letzte 7 Tage",
    period_30: "Letzte 30 Tage",
    unknown_sender: "unbekannt",
    no_entries: "Keine Einträge.",
    entries: "{n} Einträge",
    clear_archive: "Archiv leeren",
    confirm_clear_archive: "Wirklich alle Einträge im Archiv löschen?",
    pushed: "Push",
    nobody: "niemand",
    announced: "Ansage",
    quiet: "Ruhezeit",
    stored: "gespeichert",
    delivered: "zugestellt",
    cleared: "entfernt",
    replaced: "ersetzt",
    dropped: "verworfen",
    dropped_nobody_home: "verworfen (niemand zu Hause)",
    dropped_not_stored: "verworfen (nicht speichern)",
    dropped_store_full: "verworfen (Speicher voll)",
    acknowledged: "quittiert von",
    rounds: "Runden",
    answer: "Antwort",
    timeout: "keine Antwort",
    via_push: "per Push",
    via_alexa: "per Alexa",
    asked: "gefragt",
    priority: "Priorität",
    prio_emergency: "Notfall",
    prio_urgent: "Dringend",
    prio_normal: "Normal",
    prio_low: "Niedrig",
    tag: "Kennung",
    reminder: "Erinnerung",
    details: "Details",
    sender: "Absender",
    time: "Zeit",
    pending_none: "Keine gespeicherten Nachrichten.",
    deliver_all: "Alle jetzt zustellen",
    delete_all: "Alle löschen",
    confirm_delete_all: "Alle gespeicherten Nachrichten löschen, ohne sie zuzustellen?",
    deliver: "Jetzt zustellen",
    delete: "Löschen",
    confirm_delete: "Diese Nachricht löschen, ohne sie zuzustellen?",
    times: "{n}-mal, zuerst {first}",
    status_home: "Jemand ist zu Hause",
    status_away: "Niemand ist zu Hause",
    status_waiting: "wartet auf Bewegung in einem Heimkehr-Raum",
    last_delivery: "Letzte Zustellung",
    emergency_active: "Notfall aktiv",
    admin_only: "Die Einstellungen können nur Administratoren ändern.",
    save: "Speichern",
    saving: "Speichere …",
    saved: "Gespeichert – die Integration lädt neu.",
    discard: "Verwerfen",
    unsaved: "Nicht gespeicherte Änderungen",
    sec_general: "Allgemein",
    sec_presence: "Anwesenheit",
    sec_briefing: "Speicher und Briefing",
    sec_emergency: "Notfall",
    sec_alexa: "Alexa-Rückfragen",
    sec_persons: "Personen",
    sec_rooms: "Räume",
    quiet_start: "Ruhezeit Beginn",
    quiet_end: "Ruhezeit Ende",
    ai_task_entity: "KI-Aufgabe fürs Briefing",
    ai_single_message: "KI-Briefing auch bei einer einzelnen Nachricht",
    tts_entity: "TTS für Nicht-Alexa-Lautsprecher",
    show_panel: "Diese Seite in der Seitenleiste anzeigen",
    home_entity: "Anwesenheitsquelle (optional)",
    home_states: "Zustände für „zu Hause“ (mit Komma getrennt)",
    home_states_hint: "Mögliche Zustände: {states}",
    pet_mode: "Haustiermodus (erst Eingangstür)",
    entry_doors: "Eingangstüren / Schlösser",
    door_window: "Tür darf so viele Minuten vor der Ankunft geöffnet werden",
    max_pending: "Maximal gespeicherte Nachrichten (1–100)",
    push_on_arrival: "Briefing-Push gleich bei der Ankunft",
    high_priority_push: "Pushs mit hoher Priorität (Normal)",
    push_images_separately: "Gespeicherte Nachrichten mit Bild einzeln pushen",
    image_merge_seconds: "Gleiche Nachrichten mit Bild zusammenfassen innerhalb (s)",
    archive_max: "Archiv: maximale Anzahl",
    replay_count: "Briefing auf Zuruf: Anzahl Nachrichten",
    emergency_repeat_minutes: "Wiederholen alle (min)",
    emergency_repeat_max: "Maximale Wiederholungen",
    ask_alexa: "Alexa-Rückfragen (nur für Experten)",
    ask_alexa_script: "Skript für Alexa-Rückfragen",
    person: "Person",
    notify: "Push-Dienst",
    add_person: "Person hinzufügen",
    remove: "Entfernen",
    room_name: "Raumname",
    speaker: "Lautsprecher",
    presence: "Anwesenheits-Entitäten",
    return_room: "Heimkehr-Raum",
    hold_minutes: "Abklingzeit der Anwesenheit (min)",
    emergency_volume_step: "Lautstärke-Anhebung bei Notfall (0–10)",
    add_room: "Raum hinzufügen",
    new_room: "Neuer Raum",
    add: "Hinzufügen",
    choose: "– auswählen –",
    none: "– keine –",
    error: "Fehler",
    open_integration: "Integration öffnen",
    r_pushed: "Push an",
    r_announced: "Ansage auf",
    r_quiet_hours: "Ruhezeit",
    r_stored: "Gespeichert",
    r_delivered: "Zugestellt",
    r_delivered_with: "Im Briefing mit (Nachrichten)",
    r_briefing_speakers: "Briefing auf",
    r_cleared: "Entfernt",
    r_replaced: "Ersetzt",
    r_dropped: "Verworfen",
    r_acknowledged_by: "Quittiert von",
    r_rounds: "Runden",
    r_asked: "Gefragt",
    r_forwarded_to: "Weitergegeben an",
    r_alexa_speaker: "Gefragt auf",
    r_answer: "Ergebnis",
    r_value: "Antwort",
    r_by: "Von",
    r_via: "Weg",
    answer_yes: "Ja",
    answer_no: "Nein",
    answer_answered: "beantwortet",
    answer_timeout: "keine Antwort",
  },
  en: {
    title: "Domestic Intelligence Service",
    tab_archive: "Archive",
    tab_pending: "Stored",
    tab_settings: "Settings",
    search: "Search …",
    all_kinds: "All types",
    kind_send: "Notifications",
    kind_ask: "Questions",
    all_senders: "All senders",
    period_all: "All time",
    period_today: "Today",
    period_7: "Last 7 days",
    period_30: "Last 30 days",
    unknown_sender: "unknown",
    no_entries: "No entries.",
    entries: "{n} entries",
    clear_archive: "Clear archive",
    confirm_clear_archive: "Really delete all archive entries?",
    pushed: "Push",
    nobody: "nobody",
    announced: "Announced",
    quiet: "quiet hours",
    stored: "stored",
    delivered: "delivered",
    cleared: "removed",
    replaced: "replaced",
    dropped: "dropped",
    dropped_nobody_home: "dropped (nobody home)",
    dropped_not_stored: "dropped (not stored)",
    dropped_store_full: "dropped (store full)",
    acknowledged: "acknowledged by",
    rounds: "rounds",
    answer: "Answer",
    timeout: "no answer",
    via_push: "via push",
    via_alexa: "via Alexa",
    asked: "asked",
    priority: "Priority",
    prio_emergency: "Emergency",
    prio_urgent: "Urgent",
    prio_normal: "Normal",
    prio_low: "Low",
    tag: "Tag",
    reminder: "Reminder",
    details: "Details",
    sender: "Sender",
    time: "Time",
    pending_none: "No stored notifications.",
    deliver_all: "Deliver all now",
    delete_all: "Delete all",
    confirm_delete_all: "Delete all stored notifications without delivering them?",
    deliver: "Deliver now",
    delete: "Delete",
    confirm_delete: "Delete this notification without delivering it?",
    times: "{n} times, first at {first}",
    status_home: "Someone is home",
    status_away: "Nobody is home",
    status_waiting: "waiting for motion in a return room",
    last_delivery: "Last delivery",
    emergency_active: "Emergency active",
    admin_only: "Only administrators can change the settings.",
    save: "Save",
    saving: "Saving …",
    saved: "Saved – the integration reloads.",
    discard: "Discard",
    unsaved: "Unsaved changes",
    sec_general: "General",
    sec_presence: "Presence",
    sec_briefing: "Store and briefing",
    sec_emergency: "Emergency",
    sec_alexa: "Alexa questions",
    sec_persons: "Persons",
    sec_rooms: "Rooms",
    quiet_start: "Quiet hours start",
    quiet_end: "Quiet hours end",
    ai_task_entity: "AI task for the briefing",
    ai_single_message: "AI briefing also for a single notification",
    tts_entity: "TTS for non-Alexa speakers",
    show_panel: "Show this page in the sidebar",
    home_entity: "Home source (optional)",
    home_states: "States meaning 'home' (comma separated)",
    home_states_hint: "Possible states: {states}",
    pet_mode: "Pet mode (entry door first)",
    entry_doors: "Entry doors / locks",
    door_window: "Door may open this many minutes before arrival",
    max_pending: "Maximum stored notifications (1–100)",
    push_on_arrival: "Push the briefing right away on arrival",
    high_priority_push: "Push with high priority (normal)",
    push_images_separately: "Push stored notifications with an image separately",
    image_merge_seconds: "Merge identical notifications with an image within (s)",
    archive_max: "Archive: maximum entries",
    replay_count: "Briefing on demand: number of notifications",
    emergency_repeat_minutes: "Repeat every (min)",
    emergency_repeat_max: "Maximum repetitions",
    ask_alexa: "Alexa questions (experts only)",
    ask_alexa_script: "Script for Alexa questions",
    person: "Person",
    notify: "Notify service",
    add_person: "Add person",
    remove: "Remove",
    room_name: "Room name",
    speaker: "Speaker",
    presence: "Presence entities",
    return_room: "Return room",
    hold_minutes: "Presence cooldown (min)",
    emergency_volume_step: "Emergency volume boost (0–10)",
    add_room: "Add room",
    new_room: "New room",
    add: "Add",
    choose: "– choose –",
    none: "– none –",
    error: "Error",
    open_integration: "Open integration",
    r_pushed: "Push to",
    r_announced: "Announced on",
    r_quiet_hours: "Quiet hours",
    r_stored: "Stored",
    r_delivered: "Delivered",
    r_delivered_with: "In briefing with (notifications)",
    r_briefing_speakers: "Briefing on",
    r_cleared: "Removed",
    r_replaced: "Replaced",
    r_dropped: "Dropped",
    r_acknowledged_by: "Acknowledged by",
    r_rounds: "Rounds",
    r_asked: "Asked",
    r_forwarded_to: "Passed on to",
    r_alexa_speaker: "Asked on",
    r_answer: "Result",
    r_value: "Answer",
    r_by: "By",
    r_via: "Via",
    answer_yes: "Yes",
    answer_no: "No",
    answer_answered: "answered",
    answer_timeout: "no answer",
  },
};

const DOMAINS = {
  home_entity: ["input_select", "select", "input_boolean", "binary_sensor", "sensor", "alarm_control_panel", "group"],
  ai_task_entity: ["ai_task"],
  tts_entity: ["tts"],
  ask_alexa_script: ["script"],
  entry_doors: ["binary_sensor", "lock"],
  person: ["person", "device_tracker", "input_boolean", "binary_sensor"],
  speaker: ["media_player"],
  presence: ["binary_sensor", "light", "switch", "media_player", "input_boolean", "device_tracker", "remote"],
};

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const clone = (value) => JSON.parse(JSON.stringify(value));

class PresenceNotifyPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "archive";
    this._data = null;
    this._filters = { text: "", kind: "", sender: "", period: "all" };
    this._open = new Set();
    this._config = null;
    this._draft = null;
    this._status = null;
    this._unsub = null;
    this._started = false;
    this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
    this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
    this.shadowRoot.addEventListener("input", (ev) => this._onInput(ev));
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._start();
  }

  get hass() {
    return this._hass;
  }

  set narrow(value) {
    const changed = this._narrow !== value;
    this._narrow = value;
    if (changed && this._started) this._render();
  }

  set panel(value) {
    this._panel = value;
  }

  get _t() {
    const lang = (this._hass?.language || "en").startsWith("de") ? "de" : "en";
    return TEXTS[lang];
  }

  _fmt(key, values = {}) {
    let text = this._t[key] ?? key;
    for (const [k, v] of Object.entries(values)) text = text.replace(`{${k}}`, v);
    return text;
  }

  connectedCallback() {
    if (this._hass && !this._unsub) this._subscribe();
  }

  disconnectedCallback() {
    if (this._unsub) {
      this._unsub.then((unsub) => unsub()).catch(() => {});
      this._unsub = null;
    }
  }

  async _start() {
    this._started = true;
    this._render();
    await this._load();
    this._subscribe();
  }

  _subscribe() {
    if (this._unsub || !this._hass) return;
    this._unsub = this._hass.connection.subscribeMessage(
      () => this._scheduleLoad(),
      { type: "presence_notify/subscribe" },
    );
    this._unsub.catch(() => {
      this._unsub = null;
    });
  }

  _scheduleLoad() {
    clearTimeout(this._loadTimer);
    this._loadTimer = setTimeout(() => this._load(), 300);
  }

  async _ws(type, extra = {}) {
    return this._hass.callWS({ type, ...extra });
  }

  async _load() {
    try {
      this._data = await this._ws("presence_notify/data");
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    // re-subscribe after a reload of the integration dropped the subscription
    if (!this._unsub) this._subscribe();
    if (this._tab !== "settings") this._render();
    else this._renderHeaderOnly();
  }

  async _loadConfig() {
    try {
      this._config = await this._ws("presence_notify/config/get");
      this._draft = clone(this._config.options);
      this._dirty = false;
    } catch (err) {
      this._status = { error: true, text: err.message || String(err) };
    }
    this._render();
  }

  // ------------------------------------------------------------ helpers

  _name(entityId) {
    const state = this._hass?.states?.[entityId];
    return state?.attributes?.friendly_name || entityId;
  }

  _time(iso, withDate = true) {
    if (!iso) return "";
    const d = new Date(iso);
    const lang = this._hass?.language || "en";
    const opts = withDate
      ? { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }
      : { hour: "2-digit", minute: "2-digit" };
    return d.toLocaleString(lang, opts);
  }

  _entities(domains) {
    const states = this._hass?.states || {};
    return Object.keys(states)
      .filter((id) => domains.includes(id.split(".")[0]))
      .sort((a, b) => this._name(a).localeCompare(this._name(b)));
  }

  // ------------------------------------------------------------ render

  _renderHeaderOnly() {
    const status = this.shadowRoot.querySelector(".status-slot");
    if (status) status.innerHTML = this._statusLine();
  }

  _render() {
    const t = this._t;
    const tabs = ["archive", "pending", "settings"]
      .map((tab) => {
        const count = tab === "pending" && this._data?.pending?.length ? ` (${this._data.pending.length})` : "";
        return `<button class="tab ${this._tab === tab ? "active" : ""}" data-action="tab" data-tab="${tab}">${esc(t[`tab_${tab}`])}${count}</button>`;
      })
      .join("");
    let body = "";
    if (this._error) body = `<div class="card error">${esc(t.error)}: ${esc(this._error)}</div>`;
    else if (!this._data) body = `<div class="card muted">…</div>`;
    else if (this._tab === "archive") body = this._renderArchive();
    else if (this._tab === "pending") body = this._renderPending();
    else body = this._renderSettings();

    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <div class="toolbar">
        ${this._narrow ? `<button class="icon menu" data-action="menu" title="Menu">☰</button>` : ""}
        <div class="title">${esc(t.title)}</div>
      </div>
      <div class="tabs">${tabs}</div>
      <div class="content">
        <div class="status-slot">${this._statusLine()}</div>
        ${body}
      </div>`;
  }

  _statusLine() {
    const d = this._data;
    if (!d) return "";
    const t = this._t;
    const parts = [d.someone_home ? t.status_home : t.status_away];
    if (d.waiting) parts.push(t.status_waiting);
    if (d.last_delivery) parts.push(`${t.last_delivery}: ${this._time(d.last_delivery)}`);
    const emergency = d.emergency_active ? `<span class="chip danger">${esc(t.emergency_active)}</span>` : "";
    return `<div class="status">${emergency}${esc(parts.join(" · "))}</div>`;
  }

  // ------------------------------------------------------------ archive

  _filtered() {
    const f = this._filters;
    const text = f.text.trim().toLowerCase();
    let since = null;
    const now = new Date();
    if (f.period === "today") since = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    else if (f.period === "7") since = new Date(now - 7 * 86400000);
    else if (f.period === "30") since = new Date(now - 30 * 86400000);
    return [...this._data.archive]
      .reverse()
      .filter((e) => !f.kind || e.kind === f.kind)
      .filter((e) => !f.sender || (e.sender?.name || "") === f.sender)
      .filter((e) => !since || new Date(e.time) >= since)
      .filter((e) => !text || `${e.title} ${e.message} ${e.sender?.name || ""} ${e.tag || ""}`.toLowerCase().includes(text));
  }

  _renderArchive() {
    const t = this._t;
    const f = this._filters;
    const senders = [...new Set(this._data.archive.map((e) => e.sender?.name).filter(Boolean))].sort();
    const entries = this._filtered();
    const option = (value, label, current) =>
      `<option value="${esc(value)}" ${value === current ? "selected" : ""}>${esc(label)}</option>`;
    const filters = `
      <div class="filters">
        <input type="search" class="grow" placeholder="${esc(t.search)}" value="${esc(f.text)}" data-filter="text">
        <select data-filter="kind">
          ${option("", t.all_kinds, f.kind)}${option("send", t.kind_send, f.kind)}${option("ask", t.kind_ask, f.kind)}
        </select>
        <select data-filter="sender">
          ${option("", t.all_senders, f.sender)}${senders.map((s) => option(s, s, f.sender)).join("")}
        </select>
        <select data-filter="period">
          ${option("all", t.period_all, f.period)}${option("today", t.period_today, f.period)}
          ${option("7", t.period_7, f.period)}${option("30", t.period_30, f.period)}
        </select>
      </div>`;
    const list = entries.length
      ? entries.map((e) => this._renderEntry(e)).join("")
      : `<div class="card muted">${esc(t.no_entries)}</div>`;
    const clear = this._data.is_admin && this._data.archive.length
      ? `<button class="text danger" data-action="clear-archive">${esc(t.clear_archive)}</button>`
      : "";
    return `${filters}
      <div class="row between"><span class="muted">${esc(this._fmt("entries", { n: entries.length }))}</span>${clear}</div>
      <div class="list">${list}</div>`;
  }

  _chips(e) {
    const t = this._t;
    const r = e.result || {};
    const chips = [];
    const chip = (text, cls = "") => chips.push(`<span class="chip ${cls}">${esc(text)}</span>`);
    if (e.kind === "ask") {
      if (r.answer === "timeout") chip(t.timeout, "warn");
      else if (r.answer) {
        const value = r.value === "yes" ? "✓" : r.value === "no" ? "✗" : r.value;
        const via = r.via === "alexa" ? t.via_alexa : t.via_push;
        const who = r.by && r.by !== "Alexa" ? `${r.by}, ${via}` : via;
        chip(`${t.answer}: ${value} (${who})`, "ok");
      }
      if (r.asked?.length) chip(`${t.asked}: ${r.asked.join(", ")}`);
      return chips.join("");
    }
    if (e.priority && e.priority !== "normal") chip(t[`prio_${e.priority}`] || e.priority, e.priority === "emergency" || e.priority === "urgent" ? "danger" : "");
    if (e.reminder) chip(t.reminder);
    if (r.pushed) chip(`${t.pushed}: ${r.pushed.length ? r.pushed.join(", ") : t.nobody}`);
    if (r.announced?.length) chip(`${t.announced}: ${r.announced.map((s) => this._name(s)).join(", ")}`);
    if (r.quiet_hours) chip(t.quiet, "warn");
    if (r.stored && !r.delivered && !r.cleared && !r.dropped && !r.replaced) chip(t.stored, "warn");
    if (r.delivered) chip(`${t.delivered} ${this._time(r.delivered)}`, "ok");
    if (r.cleared) chip(`${t.cleared} ${this._time(r.cleared)}`);
    if (r.replaced) chip(t.replaced);
    if (r.dropped) chip(t[`dropped_${r.dropped}`] || t.dropped, "warn");
    if (r.acknowledged_by) chip(`${t.acknowledged} ${r.acknowledged_by}`, "ok");
    return chips.join("");
  }

  _renderEntry(e) {
    const t = this._t;
    const open = this._open.has(e.id);
    const icon = e.kind === "ask" ? "?" : e.priority === "emergency" ? "!" : "✉";
    const sender = e.sender?.name || t.unknown_sender;
    let details = "";
    if (open) {
      const rows = [
        [t.time, new Date(e.time).toLocaleString(this._hass?.language || "en")],
        [t.sender, `${sender}${e.sender?.entity_id ? ` (${e.sender.entity_id})` : ""}`],
        e.priority ? [t.priority, t[`prio_${e.priority}`] || e.priority] : null,
        e.tag ? [t.tag, e.tag] : null,
        ...Object.entries(e.result || {}).map(([k, v]) => [t[`r_${k}`] || k, this._detailValue(k, v)]),
      ].filter(Boolean);
      details = `<table class="details">${rows.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`).join("")}</table>`;
    }
    return `
      <div class="card entry ${open ? "open" : ""}" data-action="toggle" data-id="${esc(e.id)}">
        <div class="entry-head">
          <span class="kind kind-${esc(e.kind)} prio-${esc(e.priority || "")}">${icon}</span>
          <div class="grow">
            <div class="row between"><strong>${esc(e.title)}</strong><span class="muted small">${esc(this._time(e.time))}</span></div>
            <div class="message">${esc(e.message)}</div>
            <div class="chips"><span class="chip sender">${esc(sender)}</span>${this._chips(e)}</div>
          </div>
        </div>
        ${details}
      </div>`;
  }

  _detailValue(key, value) {
    const t = this._t;
    if (value === true) return "✓";
    if (value === false) return "✗";
    if (Array.isArray(value)) {
      if (!value.length) return t.nobody;
      return value.map((v) => (String(v).includes(".") ? this._name(v) : v)).join(", ");
    }
    if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T/.test(value)) {
      return new Date(value).toLocaleString(this._hass?.language || "en");
    }
    if (key === "dropped") return t[`dropped_${value}`] || value;
    if (key === "via") return value === "alexa" ? t.via_alexa : t.via_push;
    if (key === "answer") return t[`answer_${value}`] || value;
    if (key === "alexa_speaker") return this._name(value);
    if (value !== null && typeof value === "object") return JSON.stringify(value);
    return String(value);
  }

  // ------------------------------------------------------------ pending

  _renderPending() {
    const t = this._t;
    const items = this._data.pending || [];
    if (!items.length) return `<div class="card muted">${esc(t.pending_none)}</div>`;
    const list = items
      .map((i) => {
        const count = i.count > 1 ? `<span class="chip">${esc(this._fmt("times", { n: i.count, first: i.first || "" }))}</span>` : "";
        const image = i.data?.image ? `<img class="thumb" src="${esc(i.data.image)}" alt="">` : "";
        return `
          <div class="card">
            <div class="entry-head">
              ${image}
              <div class="grow">
                <div class="row between"><strong>${esc(i.title)}</strong><span class="muted small">${esc(i.time || "")}</span></div>
                <div class="message">${esc(i.message)}</div>
                <div class="chips">${count}${i.tag ? `<span class="chip">${esc(i.tag)}</span>` : ""}</div>
              </div>
            </div>
            <div class="row end">
              <button class="text" data-action="deliver-one" data-id="${esc(i.id)}">${esc(t.deliver)}</button>
              <button class="text danger" data-action="delete-one" data-id="${esc(i.id)}">${esc(t.delete)}</button>
            </div>
          </div>`;
      })
      .join("");
    return `
      <div class="row end">
        <button class="primary" data-action="deliver-all">${esc(t.deliver_all)}</button>
        <button class="text danger" data-action="delete-all">${esc(t.delete_all)}</button>
      </div>
      <div class="list">${list}</div>`;
  }

  // ------------------------------------------------------------ settings

  _renderSettings() {
    const t = this._t;
    if (!this._data.is_admin) return `<div class="card muted">${esc(t.admin_only)}</div>`;
    if (!this._draft) {
      if (!this._configLoading) {
        this._configLoading = true;
        this._loadConfig().finally(() => (this._configLoading = false));
      }
      return `<div class="card muted">…</div>`;
    }
    const d = this._draft;
    const c = this._config;
    const homeState = d.home_entity ? this._hass.states[d.home_entity] : null;
    const homeOptions = homeState?.attributes?.options;

    const general = this._section(t.sec_general, [
      this._field("quiet_start", this._timeInput("quiet_start")),
      this._field("quiet_end", this._timeInput("quiet_end")),
      this._field("ai_task_entity", this._picker("ai_task_entity", d.ai_task_entity, DOMAINS.ai_task_entity)),
      this._toggle("ai_single_message"),
      this._field("tts_entity", this._picker("tts_entity", d.tts_entity, DOMAINS.tts_entity)),
      this._toggle("show_panel"),
    ]);
    const presence = this._section(t.sec_presence, [
      this._field("home_entity", this._picker("home_entity", d.home_entity, DOMAINS.home_entity, true)),
      d.home_entity
        ? this._field(
            "home_states",
            `<input type="text" data-path="home_states" data-type="csv" value="${esc((d.home_states || []).join(", "))}">` +
              (homeOptions ? `<div class="hint">${esc(this._fmt("home_states_hint", { states: homeOptions.join(", ") }))}</div>` : ""),
          )
        : "",
      this._toggle("pet_mode", true),
      d.pet_mode ? this._field("entry_doors", this._multi("entry_doors", d.entry_doors || [], DOMAINS.entry_doors)) : "",
      d.pet_mode ? this._field("door_window", this._number("door_window", 0, 60)) : "",
    ]);
    const briefing = this._section(t.sec_briefing, [
      this._field("max_pending", this._number("max_pending", 1, 100)),
      this._toggle("push_on_arrival"),
      this._toggle("high_priority_push"),
      this._toggle("push_images_separately"),
      this._field("image_merge_seconds", this._number("image_merge_seconds", 0, 600)),
      this._field("archive_max", this._select("archive_max", c.archive_sizes)),
      this._field("replay_count", this._select("replay_count", c.replay_counts)),
    ]);
    const emergency = this._section(t.sec_emergency, [
      this._field("emergency_repeat_minutes", this._number("emergency_repeat_minutes", 1, 60)),
      this._field("emergency_repeat_max", this._number("emergency_repeat_max", 0, 20)),
    ]);
    const alexa = this._section(t.sec_alexa, [
      this._toggle("ask_alexa", true),
      d.ask_alexa ? this._field("ask_alexa_script", this._picker("ask_alexa_script", d.ask_alexa_script, DOMAINS.ask_alexa_script)) : "",
    ]);

    const persons = (d.persons || [])
      .map(
        (p, i) => `
        <div class="subcard">
          ${this._field("person", this._picker(`persons.${i}.person`, p.person, DOMAINS.person, true, true))}
          ${this._field("notify", this._notifySelect(`persons.${i}.notify`, p.notify, c.notify_services))}
          <div class="row end"><button class="text danger" data-action="remove-person" data-index="${i}">${esc(t.remove)}</button></div>
        </div>`,
      )
      .join("");
    const personsSection = this._section(t.sec_persons, [
      persons,
      `<button class="text" data-action="add-person">+ ${esc(t.add_person)}</button>`,
    ]);

    const rooms = (d.rooms || [])
      .map(
        (r, i) => `
        <details class="subcard" ${this._openRooms?.has(i) ? "open" : ""} data-room="${i}">
          <summary><strong>${esc(r.name || t.new_room)}</strong>
            <span class="muted small">${esc(r.speaker ? this._name(r.speaker) : "")}${r.return_room ? ` · ${esc(t.return_room)}` : ""}</span></summary>
          ${this._field("room_name", `<input type="text" data-path="rooms.${i}.name" value="${esc(r.name)}">`)}
          ${this._field("speaker", this._picker(`rooms.${i}.speaker`, r.speaker, DOMAINS.speaker))}
          ${this._field("presence", this._multi(`rooms.${i}.presence`, r.presence || [], DOMAINS.presence))}
          ${this._toggle(`rooms.${i}.return_room`, false, "return_room")}
          ${this._field("hold_minutes", this._number(`rooms.${i}.hold_minutes`, 0, 60))}
          ${this._field("emergency_volume_step", this._number(`rooms.${i}.emergency_volume_step`, 0, 10))}
          <div class="row end"><button class="text danger" data-action="remove-room" data-index="${i}">${esc(t.remove)}</button></div>
        </details>`,
      )
      .join("");
    const roomsSection = this._section(t.sec_rooms, [
      rooms,
      `<button class="text" data-action="add-room">+ ${esc(t.add_room)}</button>`,
    ]);

    const status = this._status
      ? `<div class="card ${this._status.error ? "error" : "success"}">${esc(this._status.text)}</div>`
      : "";
    const bar = `
      <div class="savebar ${this._dirty ? "dirty" : ""}">
        <span class="muted">${this._dirty ? esc(t.unsaved) : ""}</span>
        <button class="text" data-action="discard" ${this._dirty ? "" : "disabled"}>${esc(t.discard)}</button>
        <button class="primary" data-action="save" ${this._dirty && !this._saving ? "" : "disabled"}>${esc(this._saving ? t.saving : t.save)}</button>
      </div>`;
    return `${status}${general}${presence}${briefing}${emergency}${alexa}${personsSection}${roomsSection}${bar}`;
  }

  _section(title, fields) {
    return `<div class="card section"><h2>${esc(title)}</h2>${fields.filter(Boolean).join("")}</div>`;
  }

  _field(key, control) {
    return `<label class="field"><span class="label">${esc(this._t[key] || key)}</span>${control}</label>`;
  }

  _get(path) {
    return path.split(".").reduce((obj, key) => (obj == null ? undefined : obj[key]), this._draft);
  }

  _toggle(path, rerender = false, labelKey = null) {
    const key = labelKey || path;
    return `<label class="field toggle"><input type="checkbox" data-path="${esc(path)}" data-type="bool" ${rerender ? 'data-rerender="1"' : ""} ${this._get(path) ? "checked" : ""}><span>${esc(this._t[key] || key)}</span></label>`;
  }

  _timeInput(path) {
    const value = String(this._get(path) || "").slice(0, 5);
    return `<input type="time" data-path="${esc(path)}" data-type="time" value="${esc(value)}">`;
  }

  _number(path, min, max) {
    return `<input type="number" min="${min}" max="${max}" data-path="${esc(path)}" data-type="int" value="${esc(this._get(path) ?? "")}">`;
  }

  _select(path, values) {
    const current = Number(this._get(path));
    return `<select data-path="${esc(path)}" data-type="int">${values
      .map((v) => `<option value="${v}" ${v === current ? "selected" : ""}>${v}</option>`)
      .join("")}</select>`;
  }

  _notifySelect(path, current, services) {
    const list = services.includes(current) || !current ? services : [current, ...services];
    return `<select data-path="${esc(path)}" data-type="str">
      <option value="">${esc(this._t.choose)}</option>
      ${list.map((s) => `<option value="${esc(s)}" ${s === current ? "selected" : ""}>${esc(s)}</option>`).join("")}
    </select>`;
  }

  _picker(path, current, domains, rerender = false, required = false) {
    const ids = this._entities(domains);
    if (current && !ids.includes(current)) ids.unshift(current);
    return `<select data-path="${esc(path)}" data-type="str" ${rerender ? 'data-rerender="1"' : ""}>
      <option value="">${esc(required ? this._t.choose : this._t.none)}</option>
      ${ids.map((id) => `<option value="${esc(id)}" ${id === current ? "selected" : ""}>${esc(this._name(id))} (${esc(id)})</option>`).join("")}
    </select>`;
  }

  _multi(path, values, domains) {
    const chips = values
      .map(
        (id, i) =>
          `<span class="chip removable">${esc(this._name(id))}<button class="icon small" data-action="multi-remove" data-path="${esc(path)}" data-index="${i}" title="${esc(this._t.remove)}">×</button></span>`,
      )
      .join("");
    const ids = this._entities(domains).filter((id) => !values.includes(id));
    return `<div class="multi">
      <div class="chips">${chips}</div>
      <select data-action-change="multi-add" data-path="${esc(path)}">
        <option value="">+ ${esc(this._t.add)}</option>
        ${ids.map((id) => `<option value="${esc(id)}">${esc(this._name(id))} (${esc(id)})</option>`).join("")}
      </select>
    </div>`;
  }

  _set(path, value) {
    const keys = path.split(".");
    let obj = this._draft;
    for (const key of keys.slice(0, -1)) obj = obj[key];
    obj[keys[keys.length - 1]] = value;
    this._markDirty();
  }

  _markDirty() {
    this._status = null;
    if (!this._dirty) {
      this._dirty = true;
      const bar = this.shadowRoot.querySelector(".savebar");
      if (bar) {
        bar.classList.add("dirty");
        bar.querySelector(".muted").textContent = this._t.unsaved;
        bar.querySelectorAll("button").forEach((b) => (b.disabled = false));
      }
    }
  }

  _rememberOpenRooms() {
    this._openRooms = new Set(
      [...this.shadowRoot.querySelectorAll("details[data-room]")].filter((el) => el.open).map((el) => Number(el.dataset.room)),
    );
  }

  _rerenderKeepScroll() {
    this._rememberOpenRooms();
    const y = window.scrollY;
    const content = this.shadowRoot.querySelector(".content");
    const inner = content ? content.scrollTop : 0;
    this._render();
    window.scrollTo(0, y);
    const next = this.shadowRoot.querySelector(".content");
    if (next) next.scrollTop = inner;
  }

  async _save() {
    this._saving = true;
    this._status = null;
    this._rerenderKeepScroll();
    try {
      const result = await this._ws("presence_notify/config/set", { options: this._draft });
      this._config.options = result.options;
      this._draft = clone(result.options);
      this._dirty = false;
      this._status = { error: false, text: this._t.saved };
    } catch (err) {
      this._status = { error: true, text: `${this._t.error}: ${err.message || err}` };
    }
    this._saving = false;
    this._rerenderKeepScroll();
  }

  // ------------------------------------------------------------ events

  async _onClick(ev) {
    const el = ev.target.closest("[data-action]");
    if (!el || el.tagName === "SELECT") return;
    const action = el.dataset.action;
    const t = this._t;
    if (action === "menu") {
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    } else if (action === "tab") {
      this._tab = el.dataset.tab;
      this._status = null;
      this._render();
    } else if (action === "toggle") {
      if (ev.target.closest("table.details")) return;
      const id = el.dataset.id;
      if (this._open.has(id)) this._open.delete(id);
      else this._open.add(id);
      this._render();
    } else if (action === "clear-archive") {
      if (confirm(t.confirm_clear_archive)) await this._run("presence_notify/archive/clear");
    } else if (action === "deliver-all") {
      await this._run("presence_notify/pending/deliver");
    } else if (action === "delete-all") {
      if (confirm(t.confirm_delete_all)) await this._run("presence_notify/pending/clear");
    } else if (action === "deliver-one") {
      await this._run("presence_notify/pending/deliver", { ids: [el.dataset.id] });
    } else if (action === "delete-one") {
      if (confirm(t.confirm_delete)) await this._run("presence_notify/pending/delete", { item_id: el.dataset.id });
    } else if (action === "add-person") {
      this._draft.persons = [...(this._draft.persons || []), { person: "", notify: "" }];
      this._markDirty();
      this._rerenderKeepScroll();
    } else if (action === "remove-person") {
      this._draft.persons.splice(Number(el.dataset.index), 1);
      this._markDirty();
      this._rerenderKeepScroll();
    } else if (action === "add-room") {
      this._rememberOpenRooms();
      const rooms = this._draft.rooms || [];
      rooms.push({ name: "", speaker: null, presence: [], return_room: false, hold_minutes: 0, emergency_volume_step: 3 });
      this._draft.rooms = rooms;
      this._openRooms.add(rooms.length - 1);
      this._markDirty();
      const y = window.scrollY;
      this._render();
      window.scrollTo(0, y);
    } else if (action === "remove-room") {
      this._draft.rooms.splice(Number(el.dataset.index), 1);
      this._markDirty();
      this._openRooms = new Set();
      this._rerenderKeepScroll();
    } else if (action === "multi-remove") {
      ev.preventDefault();
      const list = this._get(el.dataset.path) || [];
      list.splice(Number(el.dataset.index), 1);
      this._set(el.dataset.path, list);
      this._rerenderKeepScroll();
    } else if (action === "discard") {
      this._draft = clone(this._config.options);
      this._dirty = false;
      this._status = null;
      this._rerenderKeepScroll();
    } else if (action === "save") {
      await this._save();
    }
  }

  async _run(type, extra = {}) {
    try {
      await this._ws(type, extra);
    } catch (err) {
      alert(`${this._t.error}: ${err.message || err}`);
    }
    await this._load();
  }

  _onChange(ev) {
    const el = ev.target;
    if (el.dataset.filter) {
      this._filters[el.dataset.filter] = el.value;
      this._render();
      return;
    }
    if (el.dataset.actionChange === "multi-add") {
      if (!el.value) return;
      const list = [...(this._get(el.dataset.path) || []), el.value];
      this._set(el.dataset.path, list);
      this._rerenderKeepScroll();
      return;
    }
    if (el.dataset.path) {
      this._apply(el);
      if (el.dataset.rerender) this._rerenderKeepScroll();
    }
  }

  _onInput(ev) {
    const el = ev.target;
    if (el.dataset.filter === "text") {
      this._filters.text = el.value;
      clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(() => {
        this._render();
        const input = this.shadowRoot.querySelector('[data-filter="text"]');
        if (input) {
          input.focus();
          input.setSelectionRange(input.value.length, input.value.length);
        }
      }, 250);
      return;
    }
    if (el.dataset.path && (el.type === "text" || el.type === "number")) this._apply(el);
  }

  _apply(el) {
    const type = el.dataset.type;
    let value;
    if (type === "bool") value = el.checked;
    else if (type === "int") value = el.value === "" ? null : Number(el.value);
    else if (type === "csv") value = el.value.split(",").map((s) => s.trim()).filter(Boolean);
    else if (type === "time") value = el.value ? `${el.value}:00`.slice(0, 8) : "";
    else value = el.value || null;
    this._set(el.dataset.path, value);
  }
}

const STYLE = `
  :host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, inherit); }
  .toolbar { display: flex; align-items: center; gap: 8px; height: var(--header-height, 56px); padding: 0 16px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, white); font-size: 20px; }
  .toolbar .title { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tabs { display: flex; gap: 4px; padding: 0 16px; background: var(--app-header-background-color, var(--primary-color)); }
  .tab { background: none; border: none; color: var(--app-header-text-color, white); opacity: .75; padding: 10px 14px; font-size: 14px; cursor: pointer; border-bottom: 2px solid transparent; text-transform: uppercase; letter-spacing: .05em; }
  .tab.active { opacity: 1; border-bottom-color: var(--app-header-text-color, white); }
  .content { max-width: 1000px; margin: 0 auto; padding: 16px; box-sizing: border-box; }
  .card { background: var(--card-background-color, white); border-radius: var(--ha-card-border-radius, 12px); border: 1px solid var(--divider-color); padding: 12px 16px; margin-bottom: 8px; box-shadow: var(--ha-card-box-shadow, none); }
  .card.error { border-color: var(--error-color); color: var(--error-color); }
  .card.success { border-color: var(--success-color, #4caf50); color: var(--success-color, #4caf50); }
  .section h2 { font-size: 16px; margin: 4px 0 12px; font-weight: 500; }
  .subcard { border: 1px solid var(--divider-color); border-radius: 8px; padding: 8px 12px; margin-bottom: 8px; }
  details.subcard summary { cursor: pointer; padding: 4px 0; display: flex; gap: 8px; align-items: baseline; }
  .muted { color: var(--secondary-text-color); }
  .small { font-size: 12px; }
  .status { color: var(--secondary-text-color); font-size: 13px; margin-bottom: 12px; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .between { justify-content: space-between; }
  .end { justify-content: flex-end; }
  .grow { flex: 1; min-width: 0; }
  .filters { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
  input, select { font: inherit; color: var(--primary-text-color); background: var(--card-background-color, white); border: 1px solid var(--divider-color); border-radius: 6px; padding: 8px 10px; box-sizing: border-box; min-width: 0; }
  input:focus, select:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
  .field { display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; }
  .field .label { font-size: 13px; color: var(--secondary-text-color); }
  .field.toggle { flex-direction: row; align-items: center; gap: 10px; cursor: pointer; }
  .field.toggle input { width: 18px; height: 18px; accent-color: var(--primary-color); }
  .hint { font-size: 12px; color: var(--secondary-text-color); }
  button { font: inherit; cursor: pointer; }
  button.primary { background: var(--primary-color); color: var(--text-primary-color, white); border: none; border-radius: 6px; padding: 8px 16px; }
  button.text { background: none; border: none; color: var(--primary-color); padding: 8px 10px; border-radius: 6px; }
  button.text:hover { background: rgba(127,127,127,.12); }
  button.danger { color: var(--error-color); }
  button:disabled { opacity: .4; cursor: default; }
  button.icon { background: none; border: none; color: inherit; font-size: 20px; padding: 4px 8px; }
  button.icon.small { font-size: 14px; padding: 0 0 0 6px; color: var(--secondary-text-color); }
  .entry { cursor: pointer; }
  .entry-head { display: flex; gap: 12px; align-items: flex-start; }
  .kind { flex: none; width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: rgba(127,127,127,.15); font-weight: bold; }
  .kind-ask { background: rgba(33,150,243,.18); color: var(--info-color, #2196f3); }
  .prio-emergency, .prio-urgent { background: rgba(244,67,54,.18); color: var(--error-color); }
  .message { margin: 2px 0 6px; color: var(--primary-text-color); overflow-wrap: anywhere; }
  .chips { display: flex; flex-wrap: wrap; gap: 4px; }
  .chip { font-size: 12px; padding: 2px 8px; border-radius: 10px; background: rgba(127,127,127,.15); color: var(--primary-text-color); white-space: nowrap; }
  .chip.sender { background: rgba(3,169,244,.15); }
  .chip.ok { background: rgba(76,175,80,.18); }
  .chip.warn { background: rgba(255,152,0,.2); }
  .chip.danger { background: rgba(244,67,54,.18); }
  .chip.removable { display: inline-flex; align-items: center; }
  .multi { display: flex; flex-direction: column; gap: 6px; }
  table.details { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; cursor: auto; }
  table.details th { text-align: left; font-weight: 500; color: var(--secondary-text-color); padding: 3px 12px 3px 0; vertical-align: top; width: 30%; }
  table.details td { padding: 3px 0; overflow-wrap: anywhere; }
  .thumb { width: 64px; height: 48px; object-fit: cover; border-radius: 6px; flex: none; }
  .savebar { position: sticky; bottom: 0; display: flex; gap: 8px; align-items: center; justify-content: flex-end; padding: 12px 16px; background: var(--card-background-color, white); border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px); }
  .savebar .muted { flex: 1; }
  .savebar.dirty { border-color: var(--primary-color); }
`;

customElements.define("presence-notify-panel", PresenceNotifyPanel);
