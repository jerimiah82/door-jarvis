# Door Jarvis — Calendar & Local Tasks Sync

## Design Overview

Door Jarvis needs to speak **only what is still left for today** in under 10 seconds when triggered at the door—without blocking on slow API calls.

1. **Two Data Sources**
   - **Google Calendar (API v3):** Query `events().list()` with `singleEvents=True`, `orderBy="startTime"`, `timeMin=now`, and `timeMax=end_of_day` in the local timezone (e.g. `America/Chicago`). Filtering on `timeMin=now` automatically excludes events that have already ended while keeping ongoing and upcoming events.
   - **Local JSON Task List (`tasks.json`):** Lightweight local file storing daily tasks (`id`, `title`, `done`, optional `due` in `HH:MM`, optional `priority`). Keep only tasks where `done` is `false`. Separate overdue-but-open tasks from upcoming/anytime tasks so nothing important is silently dropped.
2. **Background Refresh + Local Cache**
   - Run a background sync loop (or cron/systemd timer) every 5–10 minutes that writes the merged payload to `agenda_cache.json`.
   - At the door trigger, Door Jarvis reads `agenda_cache.json` and re-filters against `datetime.now(tz)` in memory so playback is instant and still works offline if Google Calendar is temporarily unreachable.
3. **Speech-First Output**
   - Keep spoken output short and scannable: lead with the next event (or ongoing event), mention remaining event count if > 2, and read up to the top 3 open tasks.

### Example `tasks.json`
```json
[
  {"id": "t1", "title": "Submit physics lab report", "due": "18:00", "done": false, "priority": 1},
  {"id": "t2", "title": "Pick up groceries", "due": null, "done": false, "priority": 2},
  {"id": "t3", "title": "Morning workout", "due": "08:00", "done": true, "priority": 2}
]
```

---

## Starter Python Code (`calendar_tasks_sync.py`)

```python
from __future__ import annotations

import json
from datetime import datetime, time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
DEFAULT_TZ = "America/Chicago"


def get_calendar_service(token_path: Path):
    """Build an authenticated Google Calendar API client from saved OAuth token."""
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


def fetch_remaining_calendar_events(
    service: Any,
    tz_name: str = DEFAULT_TZ,
    calendar_id: str = "primary",
) -> list[dict[str, Any]]:
    """Return today's Google Calendar events that haven't ended yet."""
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    end_of_day = datetime.combine(now.date(), time(23, 59, 59), tzinfo=tz)

    resp = (
        service.events()
        .list(
            calendarId=calendar_id,
            timeMin=now.isoformat(),
            timeMax=end_of_day.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    remaining: list[dict[str, Any]] = []
    for ev in resp.get("items", []):
        if ev.get("status") == "cancelled":
            continue
        start_raw = ev.get("start", {}).get("dateTime")
        end_raw = ev.get("end", {}).get("dateTime")
        # Skip all-day events without specific times unless you want to include them
        if not start_raw or not end_raw:
            continue
        start_dt = datetime.fromisoformat(start_raw).astimezone(tz)
        end_dt = datetime.fromisoformat(end_raw).astimezone(tz)
        if end_dt > now:
            remaining.append(
                {
                    "summary": ev.get("summary", "Untitled event"),
                    "start": start_dt.isoformat(),
                    "end": end_dt.isoformat(),
                    "ongoing": start_dt <= now < end_dt,
                }
            )
    return remaining


def load_remaining_tasks(tasks_path: Path, tz_name: str = DEFAULT_TZ) -> list[dict[str, Any]]:
    """Load local JSON tasks that are still open for today."""
    if not tasks_path.exists():
        return []

    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    raw_tasks = json.loads(tasks_path.read_text(encoding="utf-8"))

    open_tasks: list[dict[str, Any]] = []
    for task in raw_tasks:
        if task.get("done"):
            continue
        due_str = task.get("due")  # Optional "HH:MM"
        overdue = False
        if due_str:
            hour, minute = map(int, due_str.split(":"))
            due_dt = datetime.combine(now.date(), time(hour, minute), tzinfo=tz)
            overdue = due_dt < now
        open_tasks.append(
            {
                "id": task.get("id"),
                "title": task.get("title", "Untitled task"),
                "due": due_str,
                "overdue": overdue,
                "priority": task.get("priority", 99),
            }
        )

    # Sort by priority, then timed tasks before anytime tasks
    open_tasks.sort(key=lambda t: (t["priority"], t["due"] or "99:99"))
    return open_tasks


def sync_to_cache(
    token_path: Path,
    tasks_path: Path,
    cache_path: Path,
    tz_name: str = DEFAULT_TZ,
) -> dict[str, Any]:
    """Sync both sources into a local cache file for instant door-side reads."""
    events: list[dict[str, Any]] = []
    calendar_ok = True
    try:
        service = get_calendar_service(token_path)
        events = fetch_remaining_calendar_events(service, tz_name=tz_name)
    except Exception:
        calendar_ok = False
        if cache_path.exists():
            # Fall back to cached events if offline
            events = json.loads(cache_path.read_text(encoding="utf-8")).get("events", [])

    tasks = load_remaining_tasks(tasks_path, tz_name=tz_name)
    payload = {
        "updated_at": datetime.now(ZoneInfo(tz_name)).isoformat(),
        "calendar_ok": calendar_ok,
        "events": events,
        "tasks": tasks,
    }
    cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def build_spoken_brief(cache_path: Path, tz_name: str = DEFAULT_TZ, max_tasks: int = 3) -> str:
    """Re-filter cached agenda against current time and format a concise TTS string."""
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    data = json.loads(cache_path.read_text(encoding="utf-8"))

    # Re-filter cached events so stale items are never spoken
    upcoming_events = [
        ev for ev in data.get("events", []) if datetime.fromisoformat(ev["end"]) > now
    ]
    open_tasks = data.get("tasks", [])

    parts: list[str] = []
    if upcoming_events:
        first = upcoming_events[0]
        start_label = datetime.fromisoformat(first["start"]).strftime("%-I:%M %p")
        if datetime.fromisoformat(first["start"]) <= now:
            parts.append(f"Happening now: {first['summary']}.")
        else:
            parts.append(f"Next up at {start_label}: {first['summary']}.")
        extra = len(upcoming_events) - 1
        if extra == 1:
            parts.append("You have 1 more event later today.")
        elif extra > 1:
            parts.append(f"You have {extra} more events later today.")
    else:
        parts.append("Your calendar is clear for the rest of the day.")

    if open_tasks:
        top_titles = ", ".join(t["title"] for t in open_tasks[:max_tasks])
        parts.append(f"Remaining tasks: {top_titles}.")
        if len(open_tasks) > max_tasks:
            parts.append(f"Plus {len(open_tasks) - max_tasks} more on your list.")
    else:
        parts.append("No open tasks left today.")

    return " ".join(parts)
```

## Integration Notes
- **Dependencies:** `pip install google-api-python-client google-auth google-auth-oauthlib`
- **Refresh cadence:** Run `sync_to_cache(...)` every 5–10 minutes via a background thread or systemd timer; call `build_spoken_brief(...)` on door trigger for zero-latency TTS.
- **Multi-calendar support:** Loop over configured `calendar_id` values and merge/sort by `start` if pulling from both personal and school calendars.
