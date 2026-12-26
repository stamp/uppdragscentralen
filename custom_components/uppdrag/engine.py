"""Ren spellogik för Uppdragscentralen.

Inga Home Assistant-beroenden här, så att allt går att enhetstesta.
All tid skickas in utifrån (aware datetime), motorn läser aldrig klockan själv.
"""

from __future__ import annotations

import math
import uuid
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

try:  # som del av integrationen
    from .stats import MAX_HISTORY, history_row
except ImportError:  # motorn testas fristående utan Home Assistant
    from stats import MAX_HISTORY, history_row

OPEN = "open"
CLAIMED = "claimed"
WAITING = "waiting"
APPROVED = "approved"
CANCELLED = "cancelled"
EXPIRED = "expired"

ACTIVE = (OPEN, CLAIMED, WAITING)
FINAL = (APPROVED, CANCELLED, EXPIRED)

RANKS = [(1, "Rymdkadett"), (3, "Astronaut"), (5, "Pilot"), (7, "Rymdkapten"), (10, "Amiral")]

MAX_LEDGER = 3000
KEEP_FINAL_DAYS = 14


class QuestError(Exception):
    """Fel med kod (för logik) och meddelande på svenska (för människor)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def iso(dt: datetime) -> str:
    return dt.isoformat()


def parse(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def level_threshold(level: int) -> int:
    """XP som krävs för att nå en nivå. Nivå 1 = 0, nivå 2 = 25, nivå 3 = 100 ..."""
    return 25 * (level - 1) ** 2


def level_info(xp: int) -> dict[str, Any]:
    level = 1 + int(math.sqrt(max(xp, 0) / 25))
    while level_threshold(level + 1) <= xp:
        level += 1
    rank = RANKS[0][1]
    for min_level, name in RANKS:
        if level >= min_level:
            rank = name
    base = level_threshold(level)
    need = level_threshold(level + 1) - base
    return {"level": level, "rank": rank, "xp_into": xp - base, "xp_need": need}


class QuestEngine:
    """Håller uppdrag, poängbok och mål i en dict som kan sparas som JSON."""

    def __init__(self, data: dict[str, Any] | None = None, tz: tzinfo | None = None) -> None:
        self.data: dict[str, Any] = data if data is not None else {}
        self.data.setdefault("quests", {})
        self.data.setdefault("ledger", [])
        self.data.setdefault("goals", {})
        self.data.setdefault("push", {})
        self.data.setdefault("history", [])
        self.tz = tz
        self._backfill_history()

    def _backfill_history(self) -> None:
        """Ta med redan godkända uppdrag som ännu inte finns i historiken (t.ex. efter uppdatering)."""
        known = {h["quest_id"] for h in self.data["history"]}
        for quest in self.data["quests"].values():
            if quest["state"] == APPROVED and quest["claimed_by"] and quest["id"] not in known:
                self.data["history"].append(history_row(quest, quest.get("resolved_at") or quest["created_at"]))
        self.data["history"].sort(key=lambda h: h["ts"])

    # ------------------------------------------------------------------ hjälp
    def _get(self, quest_id: str) -> dict[str, Any]:
        quest = self.data["quests"].get(quest_id)
        if quest is None:
            raise QuestError("not_found", "Uppdraget finns inte längre")
        return quest

    def get(self, quest_id: str) -> dict[str, Any] | None:
        return self.data["quests"].get(quest_id)

    def find_by_key(self, unique_key: str) -> dict[str, Any] | None:
        for quest in self.data["quests"].values():
            if quest["unique_key"] == unique_key and quest["state"] in ACTIVE:
                return quest
        return None

    def _entry(
        self, kid: str, delta: int, kind: str, now: datetime, quest_id: str | None = None, note: str = ""
    ) -> dict[str, Any]:
        entry = {
            "id": uuid.uuid4().hex[:8],
            "ts": iso(now),
            "kid": kid,
            "delta": delta,
            "kind": kind,
            "quest_id": quest_id,
            "note": note,
        }
        self.data["ledger"].append(entry)
        return entry

    # ----------------------------------------------------------------- uppdrag
    def create(
        self,
        title: str,
        points: int,
        now: datetime,
        description: str = "",
        icon: str = "star",
        kids: list[str] | None = None,
        expires_at: datetime | None = None,
        verify: dict[str, str] | None = None,
        source: str | None = None,
        unique_key: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """Skapar ett uppdrag. Returnerar (uppdrag, skapades_nytt)."""
        title = (title or "").strip()
        if not title:
            raise QuestError("invalid", "Uppdraget måste ha en titel")
        try:
            points = int(points)
        except (TypeError, ValueError) as err:
            raise QuestError("invalid", "Poängen måste vara ett heltal") from err
        if not 1 <= points <= 1000:
            raise QuestError("invalid", "Poängen måste vara mellan 1 och 1000")
        if unique_key:
            existing = self.find_by_key(unique_key)
            if existing:
                return existing, False
        if verify is not None and not (verify.get("entity_id") and verify.get("state")):
            raise QuestError("invalid", "Verifiering kräver entitet och tillstånd")
        quest = {
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "description": (description or "").strip(),
            "icon": icon or "star",
            "points": points,
            "state": OPEN,
            "kids": list(kids or []),
            "claimed_by": None,
            "created_at": iso(now),
            "claimed_at": None,
            "completed_at": None,
            "resolved_at": None,
            "expires_at": iso(expires_at) if expires_at else None,
            "verify": dict(verify) if verify else None,
            "verified_at": None,
            "source": source,
            "unique_key": unique_key,
            "approved_by": None,
            "reject_count": 0,
            "note": "",
        }
        self.data["quests"][quest["id"]] = quest
        return quest, True

    def claim(self, quest_id: str, kid: str, now: datetime) -> dict[str, Any]:
        quest = self._get(quest_id)
        if quest["state"] != OPEN:
            if quest["state"] in (CLAIMED, WAITING):
                raise QuestError("not_open", "Någon har redan tagit uppdraget")
            raise QuestError("not_open", "Uppdraget är inte öppet längre")
        if quest["kids"] and kid not in quest["kids"]:
            raise QuestError("not_eligible", "Det här uppdraget är inte till dig")
        if quest["expires_at"] and parse(quest["expires_at"]) <= now:
            raise QuestError("expired", "Uppdraget har gått ut")
        quest["state"] = CLAIMED
        quest["claimed_by"] = kid
        quest["claimed_at"] = iso(now)
        return quest

    def release(self, quest_id: str, kid: str, now: datetime) -> dict[str, Any]:
        """Spelaren lämnar tillbaka ett uppdrag hen tagit, så att någon annan kan ta det."""
        quest = self._get(quest_id)
        if quest["state"] != CLAIMED or quest["claimed_by"] != kid:
            raise QuestError("not_yours", "Du har inte det här uppdraget just nu")
        quest["state"] = OPEN
        quest["claimed_by"] = None
        quest["claimed_at"] = None
        quest["completed_at"] = None
        return quest

    def complete(self, quest_id: str, kid: str, now: datetime) -> dict[str, Any]:
        """Barnet säger 'klart'. Utan sensor-bevis går uppdraget till en förälder."""
        quest = self._get(quest_id)
        if quest["state"] != CLAIMED or quest["claimed_by"] != kid:
            raise QuestError("not_yours", "Du har inte det här uppdraget just nu")
        quest["state"] = WAITING
        quest["completed_at"] = iso(now)
        return quest

    def approve(self, quest_id: str, by: str, now: datetime) -> tuple[dict[str, Any], dict[str, Any]]:
        quest = self._get(quest_id)
        if quest["state"] not in (CLAIMED, WAITING) or not quest["claimed_by"]:
            raise QuestError("not_approvable", "Uppdraget kan inte godkännas just nu")
        quest["state"] = APPROVED
        quest["approved_by"] = by
        quest["resolved_at"] = iso(now)
        entry = self._entry(quest["claimed_by"], quest["points"], "earn", now, quest["id"], quest["title"])
        self.data["history"].append(history_row(quest, iso(now)))
        del self.data["history"][:-MAX_HISTORY]
        return quest, entry

    def reject(self, quest_id: str, reason: str, now: datetime) -> dict[str, Any]:
        """Ej godkänt: tillbaka till barnet som får försöka igen."""
        quest = self._get(quest_id)
        if quest["state"] != WAITING:
            raise QuestError("not_waiting", "Uppdraget väntar inte på godkännande")
        quest["state"] = CLAIMED
        quest["completed_at"] = None
        quest["reject_count"] += 1
        quest["note"] = (reason or "").strip()
        return quest

    def cancel(self, quest_id: str, reason: str, now: datetime) -> dict[str, Any]:
        quest = self._get(quest_id)
        if quest["state"] not in ACTIVE:
            raise QuestError("not_active", "Uppdraget är redan avslutat")
        quest["state"] = CANCELLED
        quest["resolved_at"] = iso(now)
        quest["note"] = (reason or "").strip()
        return quest

    def expire(self, now: datetime) -> list[dict[str, Any]]:
        """Stänger öppna uppdrag som passerat sin tid."""
        out = []
        for quest in self.data["quests"].values():
            if quest["state"] == OPEN and quest["expires_at"] and parse(quest["expires_at"]) <= now:
                quest["state"] = EXPIRED
                quest["resolved_at"] = iso(now)
                out.append(quest)
        return out

    def on_verified(self, quest_id: str, now: datetime) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """Sensorn har sett att uppdraget gjorts.

        - taget eller väntande: godkänns direkt (sensor-bevis)
        - öppet: vi vet inte vem som gjorde det. Markera, men kräv förälder om
          någon tar uppdraget efteråt.
        """
        quest = self.data["quests"].get(quest_id)
        if quest is None or quest["state"] not in ACTIVE:
            return None, None
        if quest["state"] in (CLAIMED, WAITING):
            return self.approve(quest_id, "sensor", now)
        if not quest["verified_at"]:
            quest["verified_at"] = iso(now)
        return quest, None

    def verified_before_claim(self, quest: dict[str, Any]) -> bool:
        return bool(quest["verified_at"] and quest["claimed_at"] and quest["verified_at"] <= quest["claimed_at"])

    # ------------------------------------------------------------- poängbok
    def balance(self, kid: str) -> int:
        return sum(e["delta"] for e in self.data["ledger"] if e["kid"] == kid)

    def xp(self, kid: str) -> int:
        return sum(e["delta"] for e in self.data["ledger"] if e["kid"] == kid and e["kind"] == "earn")

    def payout(self, kid: str, amount: int | None, now: datetime, note: str = "Utbetalning") -> dict[str, Any]:
        balance = self.balance(kid)
        if amount is None:
            amount = balance
        amount = int(amount)
        if amount <= 0:
            raise QuestError("invalid", "Det finns inget att betala ut")
        if amount > balance:
            raise QuestError("invalid", f"Saldot är bara {balance} poäng")
        return self._entry(kid, -amount, "payout", now, note=note)

    def adjust(self, kid: str, delta: int, note: str, now: datetime) -> dict[str, Any]:
        delta = int(delta)
        if delta == 0:
            raise QuestError("invalid", "Justeringen får inte vara noll")
        if self.balance(kid) + delta < 0:
            raise QuestError("invalid", "Saldot kan inte bli negativt")
        return self._entry(kid, delta, "adjust", now, note=note or "Justering")

    def _local_date(self, ts: str) -> date:
        dt = parse(ts)
        return dt.astimezone(self.tz).date() if self.tz else dt.date()

    def streak(self, kid: str, now: datetime) -> int:
        """Antal dagar i rad (t.o.m. idag eller igår) med minst ett godkänt uppdrag."""
        days = {self._local_date(e["ts"]) for e in self.data["ledger"] if e["kid"] == kid and e["kind"] == "earn"}
        today = now.astimezone(self.tz).date() if self.tz else now.date()
        cursor = today if today in days else today - timedelta(days=1)
        count = 0
        while cursor in days:
            count += 1
            cursor -= timedelta(days=1)
        return count

    def stats(self, kid: str, now: datetime) -> dict[str, Any]:
        xp = self.xp(kid)
        info = level_info(xp)
        return {"balance": self.balance(kid), "xp": xp, "streak": self.streak(kid, now), **info}

    # ------------------------------------------------------------------ mål
    def set_goal(self, owner: str, title: str, target: int, now: datetime) -> dict[str, Any]:
        """owner = barnets id eller 'family'. Familjemålet räknar poäng från och med nu."""
        target = int(target)
        if target <= 0:
            raise QuestError("invalid", "Målet måste vara större än noll")
        goal = {"title": (title or "").strip() or "Mål", "target": target}
        if owner == "family":
            goal["since"] = iso(now)
        self.data["goals"][owner] = goal
        return goal

    def clear_goal(self, owner: str) -> None:
        self.data["goals"].pop(owner, None)

    def goal(self, owner: str) -> dict[str, Any] | None:
        return self.data["goals"].get(owner)

    def family_parts(self, kids: list[str]) -> dict[str, int]:
        goal = self.goal("family")
        since = goal["since"] if goal else ""
        parts = {kid: 0 for kid in kids}
        for e in self.data["ledger"]:
            if e["kind"] == "earn" and e["kid"] in parts and e["ts"] >= since:
                parts[e["kid"]] += e["delta"]
        return parts

    # ---------------------------------------------------------- notisbegränsning
    def push_allowed(self, kid: str, today: str, limit: int) -> bool:
        """Räknar notiser per barn och dag. limit 0 = obegränsat."""
        slot = self.data["push"].setdefault(kid, {"date": today, "n": 0})
        if slot["date"] != today:
            slot["date"], slot["n"] = today, 0
        if limit and slot["n"] >= limit:
            return False
        slot["n"] += 1
        return True

    # ------------------------------------------------------------- städning
    def prune(self, now: datetime) -> None:
        cutoff = iso(now - timedelta(days=KEEP_FINAL_DAYS))
        for qid in [
            q["id"] for q in self.data["quests"].values() if q["state"] in FINAL and (q["resolved_at"] or "") < cutoff
        ]:
            del self.data["quests"][qid]
        ledger = self.data["ledger"]
        if len(ledger) > MAX_LEDGER:
            # Slå ihop de äldsta posterna per barn och typ så att saldo och XP bevaras.
            fold = len(ledger) - MAX_LEDGER + 500
            old, keep = ledger[:fold], ledger[fold:]
            merged: dict[tuple[str, str], dict[str, Any]] = {}
            for e in old:
                slot = merged.setdefault(
                    (e["kid"], e["kind"]),
                    {
                        "id": uuid.uuid4().hex[:8],
                        "ts": e["ts"],
                        "kid": e["kid"],
                        "delta": 0,
                        "kind": e["kind"],
                        "quest_id": None,
                        "note": "Sammanslagen historik",
                    },
                )
                slot["delta"] += e["delta"]
                slot["ts"] = max(slot["ts"], e["ts"])
            self.data["ledger"] = sorted(merged.values(), key=lambda e: e["ts"]) + keep
