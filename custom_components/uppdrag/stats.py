"""Statistik över avklarade uppdrag. Ren Python utan beroenden till Home Assistant."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, tzinfo
from statistics import mean, median
from typing import Any

# Går det snabbare än så mellan "Ta" och "Klart" har uppdraget i praktiken redan gjorts
# (t.ex. "Klart" direkt från notisen). Då säger tiden ingenting och räknas inte med.
INSTANT_SECONDS = 30
MAX_HISTORY = 5000


def parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def history_row(quest: dict[str, Any], approved_at: str) -> dict[str, Any]:
    """Komprimerad rad som sparas när ett uppdrag godkänns. Överlever städningen av gamla uppdrag."""
    created, claimed, completed = (parse(quest.get(k)) for k in ("created_at", "claimed_at", "completed_at"))
    duration = reaction = None
    if claimed and completed:
        seconds = (completed - claimed).total_seconds()
        if seconds >= INSTANT_SECONDS:
            duration = round(seconds)
            if created:
                reaction = max(0, round((claimed - created).total_seconds()))
    return {
        "quest_id": quest["id"],
        "title": quest["title"],
        "icon": quest.get("icon", "star"),
        "points": quest["points"],
        "kid": quest["claimed_by"],
        "ts": approved_at,
        "duration": duration,
        "reaction": reaction,
    }


def _avg(values: list[int | float]) -> int | None:
    return round(mean(values)) if values else None


def _med(values: list[int | float]) -> int | None:
    return round(median(values)) if values else None


def compute(
    history: list[dict[str, Any]],
    now: datetime,
    tz: tzinfo | None = None,
    only_kid: str | None = None,
    weeks: int = 8,
) -> dict[str, Any]:
    """Sammanställer statistiken. only_kid begränsar allt till en spelares egna uppdrag."""
    rows = [h for h in history if only_kid is None or h["kid"] == only_kid]

    def local(ts: str) -> datetime:
        dt = parse(ts)
        return dt.astimezone(tz) if tz else dt

    by_title: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_kid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for h in rows:
        by_title[h["title"]].append(h)
        by_kid[h["kid"]].append(h)

    quests = []
    for title, items in by_title.items():
        durations = [h["duration"] for h in items if h["duration"] is not None]
        reactions = [h["reaction"] for h in items if h["reaction"] is not None]
        per_kid = []
        for kid in sorted({h["kid"] for h in items}):
            mine = [h for h in items if h["kid"] == kid]
            mine_d = [h["duration"] for h in mine if h["duration"] is not None]
            per_kid.append(
                {"kid": kid, "count": len(mine), "avg_seconds": _avg(mine_d), "best_seconds": min(mine_d, default=None)}
            )
        per_kid.sort(key=lambda r: -r["count"])
        fastest = min((h for h in items if h["duration"] is not None), key=lambda h: h["duration"], default=None)
        quests.append(
            {
                "title": title,
                "icon": items[-1]["icon"],
                "count": len(items),
                "points": sum(h["points"] for h in items),
                "avg_seconds": _avg(durations),
                "median_seconds": _med(durations),
                "best_seconds": fastest["duration"] if fastest else None,
                "best_kid": fastest["kid"] if fastest else None,
                "avg_reaction_seconds": _avg(reactions),
                "last_ts": max(h["ts"] for h in items),
                "per_kid": per_kid,
            }
        )
    quests.sort(key=lambda q: (-q["count"], q["title"]))

    kids = []
    for kid, items in by_kid.items():
        favorites = Counter(h["title"] for h in items).most_common(3)
        reactions = [h["reaction"] for h in items if h["reaction"] is not None]
        kids.append(
            {
                "kid": kid,
                "count": len(items),
                "points": sum(h["points"] for h in items),
                "favorites": [{"title": t, "count": n} for t, n in favorites],
                "avg_reaction_seconds": _avg(reactions),
                "active_days": len({local(h["ts"]).date() for h in items}),
            }
        )
    kids.sort(key=lambda k: -k["count"])

    weekday = [0] * 7
    for h in rows:
        weekday[local(h["ts"]).weekday()] += 1

    today = (now.astimezone(tz) if tz else now).date()
    monday = today - timedelta(days=today.weekday())
    starts = [monday - timedelta(weeks=w) for w in range(weeks - 1, -1, -1)]
    week_counts: dict[str, list[int]] = {kid: [0] * weeks for kid in by_kid}
    for h in rows:
        day = local(h["ts"]).date()
        for i, start in enumerate(starts):
            if start <= day < start + timedelta(days=7):
                week_counts[h["kid"]][i] += 1
    return {
        "total": len(rows),
        "points": sum(h["points"] for h in rows),
        "since": min((h["ts"] for h in rows), default=None),
        "quests": quests,
        "kids": kids,
        "weekday": weekday,
        "weeks": {"starts": [d.isoformat() for d in starts], "per_kid": week_counts},
    }
