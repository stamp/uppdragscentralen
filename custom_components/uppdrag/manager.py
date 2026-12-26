"""Kopplar spelmotorn till Home Assistant: lagring, händelser, notiser och sensorer."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from . import stats
from .const import (
    ACTION_PREFIX,
    CONF_KIDS,
    CONF_MAX_PUSH,
    CONF_PARENTS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    DEFAULT_MAX_PUSH,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    EVENT_PREFIX,
    ICONS,
    KID_COLORS,
    NOTIFY_TAG_PREFIX,
    PANEL_URL,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .engine import ACTIVE, OPEN, WAITING, QuestEngine, QuestError, level_info

_LOGGER = logging.getLogger(__name__)

Listener = Callable[[dict[str, Any]], None]


class UppdragManager:
    """Äger spelmotorn och allt som rör Home Assistant runt den."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.engine = QuestEngine(tz=dt_util.get_time_zone(hass.config.time_zone))
        self.kids: dict[str, dict[str, str]] = {}
        self._listeners: list[Listener] = []
        self._unsubs: list[Callable[[], None]] = []
        self._verify_entities: set[str] = set()
        self._ticks = 0

    # ---------------------------------------------------------------- livscykel
    async def async_load(self) -> None:
        stored = await self._store.async_load()
        self.engine = QuestEngine(stored if isinstance(stored, dict) else None, tz=self.engine.tz)
        await self._load_kids()
        self.engine.prune(dt_util.utcnow())
        self._refresh_verify()
        self._unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self._on_action))
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state, event_filter=self._state_filter)
        )
        self._unsubs.append(async_track_time_interval(self.hass, self._tick, timedelta(minutes=1)))

    async def async_unload(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save(self.engine.data)

    async def _load_kids(self) -> None:
        """Spelare = barn och föräldrar. Föräldrar spelar på samma villkor och har dessutom admin-rättigheter."""
        self.kids = {}
        parent_ids = list(self.entry.options.get(CONF_PARENTS, []))
        for user_id in dict.fromkeys([*self.entry.options.get(CONF_KIDS, []), *parent_ids]):
            user = await self.hass.auth.async_get_user(user_id)
            if user is None or not user.is_active:
                _LOGGER.warning("HA-användaren %s finns inte eller är avstängd", user_id)
                continue
            self.kids[user_id] = {
                "id": user_id,
                "name": user.name or ("Förälder" if user_id in parent_ids else "Barn"),
                "color": KID_COLORS[len(self.kids) % len(KID_COLORS)],
                "role": "parent" if user_id in parent_ids else "kid",
            }

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(lambda: self.engine.data, 1)

    # ---------------------------------------------------------------- lyssnare
    def add_listener(self, listener: Listener) -> Callable[[], None]:
        self._listeners.append(listener)

        def remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove

    @callback
    def _changed(self, event: dict[str, Any] | None = None) -> None:
        self._refresh_verify()
        self._save()
        for listener in list(self._listeners):
            try:
                listener(event or {})
            except Exception:  # noqa: BLE001 - en trasig lyssnare ska inte stoppa de andra
                _LOGGER.exception("Fel i lyssnare")

    def _fire(self, name: str, quest: dict[str, Any], **extra: Any) -> None:
        kid_id = quest.get("claimed_by")
        self.hass.bus.async_fire(
            f"{EVENT_PREFIX}{name}",
            {
                "quest_id": quest["id"],
                "title": quest["title"],
                "points": quest["points"],
                "kid_id": kid_id,
                "kid_name": self.kids.get(kid_id, {}).get("name") if kid_id else None,
                "unique_key": quest.get("unique_key"),
                **extra,
            },
        )

    # ------------------------------------------------------------ roller & namn
    def is_player(self, user_id: str | None) -> bool:
        """Barn och föräldrar kan båda ta uppdrag och samla poäng."""
        return user_id in self.kids

    def is_parent_id(self, user_id: str | None) -> bool:
        """Spelare som är förälder (listad som förälder i inställningarna)."""
        return self.kids.get(user_id or "", {}).get("role") == "parent"

    async def is_parent(self, user_id: str | None) -> bool:
        """Automationer och skript (inget användar-id) räknas som föräldrar."""
        if user_id is None:
            return True
        if user_id in self.entry.options.get(CONF_PARENTS, []):
            return True
        user = await self.hass.auth.async_get_user(user_id)
        return bool(user and user.is_admin)

    def resolve_kid(self, value: str | None) -> str:
        if value:
            needle = str(value).strip().lower()
            for kid in self.kids.values():
                if needle in (kid["id"].lower(), kid["name"].lower(), slugify(kid["name"])):
                    return kid["id"]
        raise ServiceValidationError(
            f"Okänd spelare: {value!r}. Barn och föräldrar väljs under Inställningar > Enheter > Uppdragscentralen"
        )

    def _kid_name(self, kid_id: str | None) -> str:
        return self.kids.get(kid_id or "", {}).get("name", "Någon")

    @staticmethod
    def _run(func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except QuestError as err:
            raise ServiceValidationError(err.message) from err

    # --------------------------------------------------------------- uppdrag
    async def async_create(
        self,
        title: str,
        points: int,
        *,
        description: str = "",
        icon: str = "star",
        kids: list[str] | None = None,
        expires_in: timedelta | None = None,
        verify: dict[str, str] | None = None,
        unique_key: str | None = None,
        source: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        now = dt_util.utcnow()
        kid_ids = [self.resolve_kid(k) for k in (kids or [])]
        quest, created = self._run(
            self.engine.create,
            title,
            points,
            now,
            description=description,
            icon=icon if icon in ICONS else "star",
            kids=kid_ids,
            expires_at=now + expires_in if expires_in else None,
            verify=verify,
            source=source,
            unique_key=unique_key,
        )
        if created:
            self._fire("created", quest)
            self._changed({"event": "created", "quest_id": quest["id"]})
            await self._notify_new(quest)
        return quest, created

    async def async_claim(self, quest_id: str, kid: str) -> dict[str, Any]:
        quest = self._run(self.engine.claim, quest_id, kid, dt_util.utcnow())
        self._fire("claimed", quest)
        self._changed({"event": "claimed", "quest_id": quest_id, "kid_id": kid})
        await self._clear_push(quest, exclude=[kid])
        return quest

    async def async_release(self, quest_id: str, kid: str) -> dict[str, Any]:
        quest = self._run(self.engine.release, quest_id, kid, dt_util.utcnow())
        self._fire("released", quest, kid_id=kid, kid_name=self._kid_name(kid))
        self._changed({"event": "released", "quest_id": quest_id, "kid_id": kid})
        await self._clear_push(quest, tags=[self._tag(quest, "approve")], to_parents=True)
        await self._notify_new(quest)
        return quest

    async def async_complete(self, quest_id: str, kid: str) -> dict[str, Any]:
        quest = self._run(self.engine.complete, quest_id, kid, dt_util.utcnow())
        self._fire("completed", quest)
        self._changed({"event": "completed", "quest_id": quest_id, "kid_id": kid})
        if self.is_parent_id(kid):
            # Föräldrar behöver inte godkännas av någon annan.
            return await self.async_approve(quest_id, kid)
        await self._notify_parents_waiting(quest)
        return quest

    async def async_approve(self, quest_id: str, by: str) -> dict[str, Any]:
        quest = self.engine.get(quest_id)
        kid = quest["claimed_by"] if quest else None
        before = self._snapshot(kid)
        quest, entry = self._run(self.engine.approve, quest_id, by, dt_util.utcnow())
        await self._after_approved(quest, entry, before)
        return quest

    async def async_reject(self, quest_id: str, reason: str = "") -> dict[str, Any]:
        quest = self._run(self.engine.reject, quest_id, reason, dt_util.utcnow())
        self._fire("rejected", quest, reason=reason)
        self._changed({"event": "rejected", "quest_id": quest_id, "kid_id": quest["claimed_by"]})
        await self._clear_push(quest, tags=[self._tag(quest, "approve")], to_parents=True)
        text = f"Inte godkänt än: {reason}" if reason else "Inte godkänt än, titta efter igen."
        await self._push(
            [quest["claimed_by"]], quest["title"], text + " Försök igen!", {"tag": self._tag(quest, "result")}
        )
        return quest

    async def async_cancel(
        self, quest_id: str | None, unique_key: str | None, reason: str = ""
    ) -> dict[str, Any] | None:
        if quest_id is None and unique_key:
            found = self.engine.find_by_key(unique_key)
            if found is None:
                return None
            quest_id = found["id"]
        quest = self._run(self.engine.cancel, quest_id, reason, dt_util.utcnow())
        self._fire("cancelled", quest, reason=reason)
        self._changed({"event": "cancelled", "quest_id": quest["id"]})
        await self._clear_push(quest, to_parents=True)
        return quest

    async def async_payout(self, kid: str, amount: int | None) -> dict[str, Any]:
        entry = self._run(self.engine.payout, kid, amount, dt_util.utcnow())
        paid = -entry["delta"]
        self.hass.bus.async_fire(
            f"{EVENT_PREFIX}payout",
            {"kid_id": kid, "kid_name": self._kid_name(kid), "points": paid, "balance": self.engine.balance(kid)},
        )
        self._changed({"event": "payout", "kid_id": kid})
        await self._push([kid], "Utbetalning", f"{paid} poäng har betalats ut. Saldo kvar: {self.engine.balance(kid)}.")
        return entry

    async def async_adjust(self, kid: str, delta: int, note: str) -> dict[str, Any]:
        entry = self._run(self.engine.adjust, kid, delta, note, dt_util.utcnow())
        self._changed({"event": "adjust", "kid_id": kid})
        return entry

    async def async_set_goal(self, owner: str, title: str, target: int) -> dict[str, Any]:
        if owner != "family":
            owner = self.resolve_kid(owner)
        goal = self._run(self.engine.set_goal, owner, title, target, dt_util.utcnow())
        self._changed({"event": "goal"})
        return goal

    # ---------------------------------------------------- efter godkännande
    def _snapshot(self, kid: str | None) -> dict[str, int]:
        if not kid:
            return {"level": 1, "balance": 0}
        return {"level": level_info(self.engine.xp(kid))["level"], "balance": self.engine.balance(kid)}

    async def _after_approved(self, quest: dict[str, Any], entry: dict[str, Any], before: dict[str, int]) -> None:
        kid = quest["claimed_by"]
        after = self._snapshot(kid)
        self._fire("approved", quest, approved_by=quest["approved_by"], balance=after["balance"])
        self._changed({"event": "approved", "quest_id": quest["id"], "kid_id": kid, "points": quest["points"]})
        await self._clear_push(quest, tags=[self._tag(quest, "approve")], to_parents=True)

        lines = [f"+{quest['points']} poäng! Saldo: {after['balance']}."]
        if after["level"] > before["level"]:
            info = level_info(self.engine.xp(kid))
            lines.append(f"Du nådde nivå {info['level']} – {info['rank']}!")
        await self._push([kid], quest["title"] + " godkänt", " ".join(lines), {"tag": self._tag(quest, "result")})

        goal = self.engine.goal(kid)
        if goal and before["balance"] < goal["target"] <= after["balance"]:
            parents = list(self.entry.options.get(CONF_PARENTS, []))
            await self._push(
                list(dict.fromkeys([kid, *parents])),
                "Mål nått!",
                f"{self._kid_name(kid)} har samlat ihop till: {goal['title']}",
            )

    # ----------------------------------------------------------- verifiering
    def _refresh_verify(self) -> None:
        self._verify_entities = {
            q["verify"]["entity_id"]
            for q in self.engine.data["quests"].values()
            if q["state"] in ACTIVE and q["verify"]
        }

    @callback
    def _state_filter(self, data: Any) -> bool:
        return data["entity_id"] in self._verify_entities

    @callback
    def _on_state(self, event: Event) -> None:
        new, old = event.data.get("new_state"), event.data.get("old_state")
        if new is None or old is None or new.state == old.state or old.state in ("unavailable", "unknown"):
            return
        entity_id = event.data["entity_id"]
        ids = [
            q["id"]
            for q in self.engine.data["quests"].values()
            if q["state"] in ACTIVE
            and q["verify"]
            and q["verify"]["entity_id"] == entity_id
            and q["verify"]["state"] == new.state
        ]
        if ids:
            self.hass.async_create_task(self._verified(ids))

    async def _verified(self, quest_ids: list[str]) -> None:
        for quest_id in quest_ids:
            current = self.engine.get(quest_id)
            before = self._snapshot(current["claimed_by"] if current else None)
            quest, entry = self.engine.on_verified(quest_id, dt_util.utcnow())
            if entry and quest:
                await self._after_approved(quest, entry, before)
            elif quest:
                self._changed({"event": "verified", "quest_id": quest_id})

    # ------------------------------------------------------------- bakgrund
    async def _tick(self, _now: datetime) -> None:
        now = dt_util.utcnow()
        expired = self.engine.expire(now)
        for quest in expired:
            self._fire("expired", quest)
            await self._clear_push(quest)
        self._ticks += 1
        if self._ticks % 60 == 0:
            self.engine.prune(now)
        if expired:
            self._changed({"event": "expired"})

    # --------------------------------------------------------------- notiser
    @staticmethod
    def _tag(quest: dict[str, Any], kind: str = "new") -> str:
        return f"{NOTIFY_TAG_PREFIX}{quest['id']}_{kind}"

    def _services_for(self, user_id: str) -> list[str]:
        services = []
        for entry in self.hass.config_entries.async_entries("mobile_app"):
            if entry.data.get("user_id") != user_id:
                continue
            service = f"mobile_app_{slugify(entry.data.get('device_name', ''))}"
            if self.hass.services.has_service("notify", service):
                services.append(service)
        return services

    def _is_quiet(self, now_local: datetime) -> bool:
        start = time.fromisoformat(self.entry.options.get(CONF_QUIET_START, DEFAULT_QUIET_START))
        end = time.fromisoformat(self.entry.options.get(CONF_QUIET_END, DEFAULT_QUIET_END))
        current = now_local.time()
        if start == end:
            return False
        return start <= current < end if start < end else (current >= start or current < end)

    async def _push(self, user_ids: list[str], title: str, message: str, data: dict[str, Any] | None = None) -> None:
        payload_data = {
            "group": "uppdrag",
            "channel": "Uppdrag",
            "importance": "high",
            "url": f"/{PANEL_URL}",
            "clickAction": f"/{PANEL_URL}",
            **(data or {}),
        }
        for user_id in dict.fromkeys(user_ids):
            for service in self._services_for(user_id):
                await self.hass.services.async_call(
                    "notify", service, {"title": title, "message": message, "data": payload_data}, blocking=False
                )

    async def _clear_push(
        self,
        quest: dict[str, Any],
        exclude: list[str] | None = None,
        tags: list[str] | None = None,
        to_parents: bool = False,
    ) -> None:
        """Tar bort notiser (t.ex. 'Jag tar det!') hos alla som inte längre ska se dem."""
        recipients = [k for k in self.kids if k not in (exclude or [])]
        if to_parents:
            recipients += list(self.entry.options.get(CONF_PARENTS, []))
        for tag in tags or [self._tag(quest, "new")]:
            for user_id in dict.fromkeys(recipients):
                for service in self._services_for(user_id):
                    await self.hass.services.async_call(
                        "notify", service, {"message": "clear_notification", "data": {"tag": tag}}, blocking=False
                    )

    async def _notify_new(self, quest: dict[str, Any]) -> None:
        now_local = dt_util.now()
        if self._is_quiet(now_local):
            return
        limit = int(self.entry.options.get(CONF_MAX_PUSH, DEFAULT_MAX_PUSH))
        today = now_local.date().isoformat()
        eligible = quest["kids"] or list(self.kids)
        recipients = [k for k in eligible if k in self.kids and self.engine.push_allowed(k, today, limit)]
        if not recipients:
            return
        await self._push(
            recipients,
            f"Nytt uppdrag: {quest['title']}",
            f"+{quest['points']} poäng. Först till kvarn!",
            {
                "tag": self._tag(quest, "new"),
                "actions": [
                    {"action": f"{ACTION_PREFIX}CLAIM_{quest['id']}", "title": "Jag tar det!"},
                    {"action": f"{ACTION_PREFIX}DONE_{quest['id']}", "title": "Klart"},
                ],
            },
        )

    async def _notify_parents_waiting(self, quest: dict[str, Any]) -> None:
        parents = list(self.entry.options.get(CONF_PARENTS, []))
        # En förälder som själv gjort uppdraget får inte godkännandenotisen, om det finns någon annan som kan godkänna.
        others = [p for p in parents if p != quest["claimed_by"]]
        parents = others or parents
        if not parents:
            return
        text = f"{self._kid_name(quest['claimed_by'])} säger att det är klart (+{quest['points']} poäng)."
        if quest["verify"]:
            if self.engine.verified_before_claim(quest):
                text += " Sensorn såg att det gjordes innan uppdraget togs."
            else:
                text += " Sensorn har inte bekräftat ännu."
        await self._push(
            parents,
            quest["title"],
            text,
            {
                "tag": self._tag(quest, "approve"),
                "actions": [
                    {"action": f"{ACTION_PREFIX}APPROVE_{quest['id']}", "title": "Godkänn"},
                    {"action": f"{ACTION_PREFIX}REJECT_{quest['id']}", "title": "Inte klart"},
                ],
            },
        )

    @callback
    def _on_action(self, event: Event) -> None:
        action = str(event.data.get("action", ""))
        if not action.startswith(ACTION_PREFIX):
            return
        verb, _, quest_id = action[len(ACTION_PREFIX) :].partition("_")
        user_id = event.context.user_id
        if user_id:
            self.hass.async_create_task(self._handle_action(verb, quest_id, user_id))

    async def _handle_action(self, verb: str, quest_id: str, user_id: str) -> None:
        try:
            if verb == "CLAIM" and self.is_player(user_id):
                await self.async_claim(quest_id, user_id)
            elif verb == "DONE" and self.is_player(user_id):
                # "Klart" direkt från notisen, även om man glömde ta uppdraget.
                quest = self.engine.get(quest_id)
                if quest and quest["state"] == OPEN:
                    await self.async_claim(quest_id, user_id)
                await self.async_complete(quest_id, user_id)
            elif verb in ("APPROVE", "REJECT") and await self.is_parent(user_id):
                if verb == "APPROVE":
                    await self.async_approve(quest_id, user_id)
                else:
                    await self.async_reject(quest_id, "")
        except ServiceValidationError as err:
            await self._push([user_id], "Uppdrag", str(err))

    # ------------------------------------------------ data till panelen & sensorer
    def public_quest(self, quest: dict[str, Any], user_id: str | None) -> dict[str, Any]:
        kid = quest["claimed_by"]
        can_claim = (
            quest["state"] == OPEN and self.is_player(user_id) and (not quest["kids"] or user_id in quest["kids"])
        )
        return {
            "id": quest["id"],
            "title": quest["title"],
            "description": quest["description"],
            "icon": quest["icon"],
            "points": quest["points"],
            "state": quest["state"],
            "kids": quest["kids"],
            "claimed_by": kid,
            "claimed_by_name": self._kid_name(kid) if kid else None,
            "mine": bool(kid and kid == user_id),
            "can_claim": can_claim,
            "created_at": quest["created_at"],
            "expires_at": quest["expires_at"],
            "has_verify": bool(quest["verify"]),
            "verified_early": self.engine.verified_before_claim(quest)
            if quest["claimed_at"]
            else bool(quest["verified_at"]),
            "reject_count": quest["reject_count"],
            "note": quest["note"],
        }

    def kid_summary(self, kid_id: str, now: datetime | None = None) -> dict[str, Any]:
        now = now or dt_util.utcnow()
        quests = self.engine.data["quests"].values()
        return {
            **self.kids[kid_id],
            **self.engine.stats(kid_id, now),
            "goal": self.engine.goal(kid_id),
            "waiting": sum(1 for q in quests if q["state"] == WAITING and q["claimed_by"] == kid_id),
        }

    def state_for(self, user: Any) -> dict[str, Any]:
        now = dt_util.utcnow()
        user_id = user.id
        is_parent = bool(user.is_admin or user_id in self.entry.options.get(CONF_PARENTS, []))
        player = self.is_player(user_id)
        # "kid" behålls som alias för "player" så att en cachad gammal panel fortsätter fungera.
        me = {"id": user_id, "name": user.name, "player": player, "kid": player, "parent": is_parent}
        if not player and not is_parent:
            return {"me": me, "kids": [], "quests": [], "family": None, "now": now.isoformat()}
        quests = [q for q in self.engine.data["quests"].values() if q["state"] in ACTIVE]
        quests.sort(key=lambda q: q["created_at"], reverse=True)
        parts = self.engine.family_parts(list(self.kids))
        family_goal = self.engine.goal("family")
        out: dict[str, Any] = {
            "me": me,
            "kids": [self.kid_summary(k, now) for k in self.kids],
            "quests": [self.public_quest(q, user_id) for q in quests],
            "family": {
                "title": family_goal["title"],
                "target": family_goal["target"],
                "total": sum(parts.values()),
                "parts": [{**self.kids[k], "points": p} for k, p in parts.items()],
            }
            if family_goal
            else None,
            "now": now.isoformat(),
        }
        if is_parent:
            out["ledger"] = [
                {**e, "kid_name": self._kid_name(e["kid"])} for e in reversed(self.engine.data["ledger"][-30:])
            ]
        return out

    def stats_for(self, user: Any, kid: str | None = None) -> dict[str, Any]:
        """Statistik. Föräldrar ser allt (eller en vald spelare), övriga spelare bara sina egna siffror."""
        now = dt_util.utcnow()
        is_parent = bool(user.is_admin or user.id in self.entry.options.get(CONF_PARENTS, []))
        if is_parent:
            only = kid if kid in self.kids else None
        elif self.is_player(user.id):
            only = user.id
        else:
            raise ServiceValidationError("Du är inte med i spelet")
        result = stats.compute(self.engine.data["history"], now, self.engine.tz, only_kid=only)
        names = {k: self._kid_name(k) for k in self.kids}
        for row in (*result["kids"], *(r for q in result["quests"] for r in q["per_kid"])):
            row["name"] = names.get(row["kid"], "Okänd")
        for q in result["quests"]:
            q["best_name"] = names.get(q["best_kid"]) if q["best_kid"] else None
        result["names"] = names
        result["colors"] = {k: v.get("color", "#5B8CFF") for k, v in self.kids.items()}
        result["scope"] = "all" if only is None else "kid"
        result["players"] = [{"id": k, "name": v["name"]} for k, v in self.kids.items()] if is_parent else []
        return result

    # statistik för sensorer
    def count_state(self, state: str) -> int:
        return sum(1 for q in self.engine.data["quests"].values() if q["state"] == state)

    def brief_quests(self, states: tuple[str, ...]) -> list[dict[str, Any]]:
        return [
            {
                "id": q["id"],
                "title": q["title"],
                "points": q["points"],
                "state": q["state"],
                "claimed_by": self._kid_name(q["claimed_by"]) if q["claimed_by"] else None,
            }
            for q in self.engine.data["quests"].values()
            if q["state"] in states
        ]
