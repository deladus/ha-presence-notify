# Changelog

## 0.8.0b2 (beta)
- **Reminders come again without a reaction:** if nobody presses "Done" or "Remind me later", the reminder is sent again after `remind_every` minutes (push and announcement; only push during quiet hours). New field `remind_max` for `presence_notify.send`: at most this many times in a row (default 3, `0` = only after "Remind me later" as before). This also applies to existing automations with `reminder: true`
- **Reminders in the briefing:** if several notifications were missed, a reminder also gets its own push with "Done" and "Remind me later" (before, the buttons were lost in the summary). The time starts again after coming home
- Deleting a stored reminder on the page or with "clear" also ends the reminder

## 0.8.0b1 (beta)
- **Own page in the sidebar** ("Intelligence Service" / "Nachrichtendienst"), added automatically for every user, can be switched off in the general settings (new option "Sidebar page")
  - **Archive:** search, filter by type, sender and period, details per entry; clear the archive (administrators)
  - **Stored:** deliver or delete stored notifications one by one or all at once (delivering a single one keeps waiting for the rest)
  - **Settings** (administrators): all general settings, persons with their notify service and rooms – add, edit, remove – without the detour via Devices & services. Checked before saving (e.g. unique room names, pet mode needs a door); saving reloads the integration
  - Updates live; German and English; works in light and dark themes and on the phone
- WebSocket API for the page: `presence_notify/data`, `/subscribe`, `/pending/delete`, `/pending/deliver`, `/pending/clear`, `/archive/clear`, `/config/get`, `/config/set` (settings and archive clearing for administrators only)
- Stored notifications now have an id
- Fix: in the archive, a call from a user account without a person showed the user id as sender – now the name of the user account

## 0.7.0b1 (beta)
- **Archive:** every `presence_notify.send` and `presence_notify.ask` is kept with its sender and result, in its own file (not the recorder)
  - Sender: the automation or script behind the call, found through its context – no extra field in your automations. From the UI: the person; re-sent reminders: "Reminder"
  - Result: push to whom, announced on which speakers, quiet hours, stored, delivered later with the briefing, removed with `clear`, dropped (nobody home / not stored / store full); emergencies: acknowledged by whom and how many rounds; questions: asked, answer, value, by, via push or Alexa
  - Size: 50, 100 (default) or 200 entries in the general settings, and nothing older than 30 days
  - New sensor *Notification archive* (number of entries, latest 10 as attribute, not recorded), new actions `presence_notify.get_archive` (filter by sender, time, type; returns the entries) and `presence_notify.clear_archive`
- **Briefing on demand:** new action `presence_notify.replay` reads out the latest notifications again ("What's new?"), also those already delivered. Number in the general settings (3, 4 or 5) or `count`; summarized by the AI task if set; also during quiet hours; `announce: false` only returns the text (e.g. for Assist). README: Alexa routine and Assist examples
- **AI briefing for a single notification:** with an AI task, a single missed notification is now also announced as AI text with "Welcome home" (image and reminder buttons are kept). New setting "AI briefing also for a single notification" (on by default, only matters with an AI task). Without AI it stays "Missed: …"
- `presence_notify.send`: new field `click_url` – dashboard path or link that opens when the push is tapped (sets `url` and `clickAction`)

## 0.6.0b2 (beta)
- Fix `presence_notify.ask` with numbers via Alexa: with a unit ("twenty degrees") the Alexa skill sends today's date instead of the number, and the integration took the day as the answer (24 instead of 20). A date or duration is no longer read as a number; Alexa asks once more: "Please say just the number, without a unit"
- Text questions: a date from the Alexa skill is passed on as readable text (e.g. 24.11.2026) instead of raw JSON
- Debug log: type and value of every Alexa answer to a question
- README and field description: say numbers without a unit

## 0.6.0b1 (beta)
- `presence_notify.ask`: open answers with the new field `answer_type`
  - **Choice** (`choice` + `options`): one push button per option (up to three), more options as text input with the options listed; Alexa's spoken answer is matched to the closest option (a number picks the option at that position)
  - **Number** (`number`): text input in the push, spoken number via Alexa
  - **Text** (`text`): free text input in the push, Alexa passes on what was said
  - An answer that does not fit is asked again (push with a hint, Alexa once more)
  - New field `text_answer`: what Alexa says after the answer, `{value}` is replaced
  - The response now also contains `value`; `answer` is `answered` for the new types. Yes/no questions work as before
- Fix: the info to the others after an Alexa answer said "Decided via Alexa decided: yes" – now "Decided via Alexa: yes."

## 0.5.0b1 (beta)
- `presence_notify.send`: new fields `reminder` and `remind_every` (minutes, default 60). The push gets "Done" and "Remind me later"
  - **Remind me later:** the push is removed from all phones and the reminder comes again after `remind_every` minutes – push and announcement, with a counter ("snoozed 2 times"). If nobody is home by then, it is stored and comes with the briefing
  - **Done** (by anyone) ends the reminder for everyone; `presence_notify.clear` with the tag ends it as well (e.g. washing machine door opened)
  - A reminder is always handled as priority normal. Without a tag one is generated. A new reminder with the same tag replaces the old one. Reminders and their next time survive restarts

## 0.4.2b1 (beta)
- `presence_notify.send`: new field `push_to` – `all`, `present` or `absent`. Without it the priority decides as before (urgent: everyone, normal/low: persons at home). E.g. doorbell: announcement for those at home, push only for those away. Normal with `absent`/`all` while nobody is home: everyone gets the push, stored only if `store` is on
- `presence_notify.send`: new field `recipients` – push only to these persons (combined with `push_to`). Announcements still depend on the rooms
- `presence_notify.send`: new field `announcement` – separate text for the speakers instead of "Title: Message" (emphasized as a whole for urgent and emergency)
- Emergencies ignore `push_to` and `recipients` and always reach everyone

## 0.4.1b1 (beta)
- `presence_notify.send`: new field `store` – **only for priority normal**. Off: when nobody is home the notification is dropped instead of stored, so it is not part of the briefing after coming home (e.g. a dryer recommendation). Urgent, emergency and low notifications are never stored anyway
- `presence_notify.send`: new field `remove_after` (minutes): the push is removed from all phones and the notification from the store after that time. Sending again with the same tag starts the time again, without a tag one is generated, survives restarts. Not for emergencies
- Fix: Alexa no longer stays silent when someone answers after the decision was already made. Emergency: "yes" after it was acknowledged → "Thanks, the emergency was already acknowledged by X" (or "the problem is already solved" after `presence_notify.clear`); "no" still counts as no answer. `ask`: an Alexa answer after someone decided by push → "Thanks, X already decided: yes/no"

## 0.4.0b3 (beta)
- Emergency: if it is acknowledged while the announcement is being prepared (e.g. "Seen" pressed right after the push), the announcement and Alexa's "Did you hear that?" are skipped

## 0.4.0b2 (beta)
- Emergency volume boost on Alexa speakers now uses a relative voice command ("volume up by 3" / "down by 3"). Alexa Media only reports the volume while a device is playing, so idle Echos were not raised before. If the volume is known, the step is limited to what fits below 10, so it is restored exactly

## 0.4.0b1 (beta)
- `presence_notify.send`: new field `priority` with four levels
  - **Emergency:** push to everyone (Android alarm channel, iOS critical alert) with a "Seen" button, announcement on all speakers – also during quiet hours and when nobody is home – with the title emphasized. Each speaker is turned up by an adjustable step per room (new room setting, default 3, max. 10) and set back afterwards. Repeated every X minutes up to a maximum (new general settings, default 2 min / 5 times) until acknowledged: "Seen" in the push (the others are told who acknowledged), yes to Alexa's "Did you hear that?" (with Alexa questions), the new button entity "Acknowledge emergency", or `presence_notify.clear` with the same tag
  - **Urgent:** push to everyone right away, also when nobody is home (high priority); announcement with emphasis, but not during quiet hours
  - **Normal:** default, unchanged behavior
  - **Low:** push only (Android normal priority, iOS passive), only when someone is home – otherwise dropped, not stored
- `presence_notify.send`: new field `tag`. A stored notification with the same tag is replaced
- New action `presence_notify.clear`: removes a tagged notification from all phones and from the stored notifications (not part of the briefing anymore) and ends an emergency with that tag
- Alexa announcements with emphasis use SSML (`method: speak`); other speakers get plain text
- The setting "Send push notifications with high priority" now applies to normal notifications only

## 0.3.2b1 (beta)
- Rooms: the hold time field is now called "Presence cooldown (minutes)" and its description explains that 0 means off and that it adds to the sensor's own cooldown
- General settings: "Maximum stored notifications" now explains the range (1–100, default 20), that identical notifications share one slot, that notifications with an image take one slot each and that the oldest is dropped when the store is full

## 0.3.1b1 (beta)
- Rooms: optional presence cooldown – a room still counts as occupied for X minutes after its presence entities went off (announcements and questions only). Questions go to the room with the most recent detection
- Rooms: `remote` entities (e.g. Harmony Hub) can be used as presence entities
- `presence_notify.send`: new field `actions` to add push buttons in the editor (title, optional ID, optional link) without writing YAML
- Fix iOS: high priority now uses `interruption-level: time-sensitive` (the previous key had no effect on iOS); a custom `push` block in `data` is merged instead of replacing it
- Fix: removing an answered question from the phones and the "X decided" info are now also sent with high priority, so they are not delayed on Android

## 0.3.0b1 (beta)
- New action `presence_notify.ask`: yes/no question by push with buttons to everyone at home (or the first person with a "Pass on" button when nobody is home). First answer wins, returns `answer` and `by`
- Pet mode (optional): after coming home, motion in a return room only counts once an entry door was opened or a lock unlocked (a door opened up to X minutes before the arrival counts too) – pets or a robot vacuum no longer trigger the briefing early
- Optional Alexa questions (experts only): switch in the general settings plus script selection, guide in `docs/alexa-rueckfragen.md`

## 0.2.0b2 (beta)
- Notifications with a camera image (e.g. doorbell) get their own snapshot when stored, so the picture shows the right moment
- They are not merged/counted, except an identical one within 30 s (configurable): the same person ringing twice
- One picture: attached to the briefing push (one push only). Several: one grouped push per picture
- Snapshots are stored in the media folder (needs login) and deleted 15 minutes after delivery
- Push service list hides Alexa Media announce services
- Room setup hides speakers and presence entities already used by another room

## 0.2.0b1 (beta)
- Renamed to Domestic Intelligence Service / Heimischer Nachrichtendienst
- Briefing push is sent right away on arrival (option), announcement waits for motion
- On/off helpers and device trackers can be used as persons (for testing)
- Own icon (shown in Home Assistant 2026.3+)
- Optional home source (house mode select, anyone-home sensor, alarm panel) with selectable "home" states

## 0.1.0
- First internal version
