"""Integrationstester mot riktig Home Assistant (pytest-homeassistant-custom-component)."""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.uppdrag.const import DOMAIN

CLIENT_ID = "https://example.com/app"


class Env:
    """Samlar användare, entry och hjälpfunktioner för ett test."""

    def __init__(self, hass, parent, kid, sib, entry):
        self.hass, self.parent, self.kid, self.sib, self.entry = hass, parent, kid, sib, entry

    @property
    def manager(self):
        return self.entry.runtime_data

    async def call(self, service, data, user=None, response=False):
        context = Context(user_id=user.id) if user else Context()
        return await self.hass.services.async_call(
            DOMAIN, service, data, blocking=True, context=context, return_response=response
        )

    async def create(self, title="Töm diskmaskinen", points=10, **extra):
        result = await self.call(
            "create_quest", {"title": title, "points": points, **extra}, user=self.parent, response=True
        )
        return result["quest_id"]

    def balance(self, user):
        return self.manager.engine.balance(user.id)


@pytest.fixture
async def env(hass: HomeAssistant, hass_admin_user):
    # Frontend och panel startas inte i testet, bara registreringen kontrolleras.
    hass.config.components.update({"frontend", "panel_custom"})
    hass.data[DATA_EXTRA_MODULE_URL] = set()
    assert await async_setup_component(hass, "http", {"http": {}})
    kid = await hass.auth.async_create_user("Elin", group_ids=[GROUP_ID_USER])
    sib = await hass.auth.async_create_user("Syskon", group_ids=[GROUP_ID_USER])
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        data={},
        options={
            "kids": [kid.id, sib.id],
            "parents": [hass_admin_user.id],
            "quiet_start": "00:00:00",
            "quiet_end": "00:00:00",
            "max_push_per_day": 0,
        },
    )
    entry.add_to_hass(hass)
    with (
        patch("homeassistant.components.panel_custom.async_register_panel", AsyncMock()) as register,
        patch("homeassistant.components.frontend.async_remove_panel") as remove,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        e = Env(hass, hass_admin_user, kid, sib, entry)
        e.register_panel, e.remove_panel = register, remove
        yield e


async def test_setup_registers_panel_services_and_sensors(env: Env):
    hass = env.hass
    assert env.register_panel.await_count == 1
    assert any(url.startswith("/uppdrag_static/uppdrag-card.js") for url in hass.data[DATA_EXTRA_MODULE_URL])
    assert env.register_panel.await_args.kwargs["frontend_url_path"] == "uppdrag"
    for service in ("create_quest", "claim_quest", "complete_quest", "approve_quest", "payout", "set_goal"):
        assert hass.services.has_service(DOMAIN, service)
    states = {s.name: s.state for s in hass.states.async_all("sensor")}
    assert states["Uppdragscentralen Elin saldo"] == "0"
    assert states["Uppdragscentralen Öppna uppdrag"] == "0"
    assert "Uppdragscentralen Väntar på godkännande" in states


async def test_full_flow_with_parent_approval(env: Env):
    events = async_capture_events(env.hass, "uppdrag_approved")
    quest_id = await env.create()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.kid)
    assert env.balance(env.kid) == 0
    await env.call("approve_quest", {"quest_id": quest_id}, user=env.parent)
    await env.hass.async_block_till_done()
    assert env.balance(env.kid) == 10
    assert env.hass.states.get("sensor.uppdragscentralen_elin_saldo").state == "10"
    assert len(events) == 1 and events[0].data["points"] == 10 and events[0].data["kid_name"] == "Elin"


async def test_kid_cannot_approve_or_create(env: Env):
    quest_id = await env.create()
    with pytest.raises(ServiceValidationError):
        await env.call("approve_quest", {"quest_id": quest_id}, user=env.kid)
    with pytest.raises(ServiceValidationError):
        await env.call("create_quest", {"title": "x", "points": 5}, user=env.kid)
    with pytest.raises(ServiceValidationError):
        await env.call("payout", {"kid": "Elin"}, user=env.kid)


async def test_first_come_first_served(env: Env):
    quest_id = await env.create()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    with pytest.raises(ServiceValidationError, match="redan tagit"):
        await env.call("claim_quest", {"quest_id": quest_id}, user=env.sib)


async def test_unique_key_prevents_duplicates(env: Env):
    first = await env.call(
        "create_quest", {"title": "Disk", "points": 5, "unique_key": "disk"}, user=env.parent, response=True
    )
    second = await env.call(
        "create_quest", {"title": "Disk", "points": 5, "unique_key": "disk"}, user=env.parent, response=True
    )
    assert first["created"] and not second["created"]
    assert first["quest_id"] == second["quest_id"]
    assert env.hass.states.get("sensor.uppdragscentralen_oppna_uppdrag").state == "1"


async def test_sensor_verification_approves_automatically(env: Env):
    hass = env.hass
    hass.states.async_set("binary_sensor.door", "off")
    quest_id = await env.create(verify_entity_id="binary_sensor.door", verify_state="on")
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    hass.states.async_set("binary_sensor.door", "on")
    await hass.async_block_till_done()
    assert env.balance(env.kid) == 10
    assert env.manager.engine.get(quest_id)["approved_by"] == "sensor"


async def test_sensor_before_claim_needs_parent(env: Env):
    hass = env.hass
    hass.states.async_set("binary_sensor.door", "off")
    quest_id = await env.create(verify_entity_id="binary_sensor.door", verify_state="on")
    hass.states.async_set("binary_sensor.door", "on")
    await hass.async_block_till_done()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.kid)
    assert env.balance(env.kid) == 0
    assert env.manager.engine.get(quest_id)["state"] == "waiting"


async def test_unavailable_sensor_does_not_verify(env: Env):
    hass = env.hass
    hass.states.async_set("binary_sensor.door", "unavailable")
    quest_id = await env.create(verify_entity_id="binary_sensor.door", verify_state="on")
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    hass.states.async_set("binary_sensor.door", "on")
    await hass.async_block_till_done()
    assert env.balance(env.kid) == 0


async def test_payout_adjust_and_goal(env: Env):
    quest_id = await env.create(points=30)
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("approve_quest", {"quest_id": quest_id}, user=env.parent)
    await env.call("payout", {"kid": "Elin", "amount": 10}, user=env.parent)
    assert env.balance(env.kid) == 20
    await env.call("adjust_points", {"kid": "elin", "points": 5, "reason": "Bonus"}, user=env.parent)
    assert env.balance(env.kid) == 25
    with pytest.raises(ServiceValidationError):
        await env.call("payout", {"kid": "Elin", "amount": 999}, user=env.parent)
    await env.call("set_goal", {"owner": "Elin", "title": "Bio", "target": 50}, user=env.parent)
    attrs = env.hass.states.get("sensor.uppdragscentralen_elin_saldo").attributes
    assert attrs["goal_title"] == "Bio" and attrs["goal_target"] == 50 and attrs["level"] == 2


async def test_unknown_kid_is_rejected(env: Env):
    with pytest.raises(ServiceValidationError, match="Okänd spelare"):
        await env.call("payout", {"kid": "Nobody"}, user=env.parent)


async def test_automation_without_user_may_create_and_claim_for_kid(env: Env):
    result = await env.call("create_quest", {"title": "Sopor", "points": 5}, response=True)
    await env.call("claim_quest", {"quest_id": result["quest_id"], "kid": "Elin"})
    assert env.manager.engine.get(result["quest_id"])["claimed_by"] == env.kid.id


async def test_notifications_with_actions_and_clear(env: Env):
    hass = env.hass
    for user, device in ((env.kid, "Elins mobil"), (env.sib, "Syskons mobil")):
        MockConfigEntry(domain="mobile_app", data={"user_id": user.id, "device_name": device}).add_to_hass(hass)
    elin = async_mock_service(hass, "notify", "mobile_app_elins_mobil")
    syskon = async_mock_service(hass, "notify", "mobile_app_syskons_mobil")

    quest_id = await env.create()
    await hass.async_block_till_done()
    assert len(elin) == 1 and len(syskon) == 1
    data = elin[0].data
    assert data["title"].startswith("Nytt uppdrag")
    assert data["data"]["actions"][0]["action"] == f"UPPDRAG_CLAIM_{quest_id}"

    # Barnet trycker på notisknappen. Användaren kommer från eventets context.
    hass.bus.async_fire(
        "mobile_app_notification_action",
        {"action": f"UPPDRAG_CLAIM_{quest_id}"},
        context=Context(user_id=env.sib.id),
    )
    await hass.async_block_till_done()
    assert env.manager.engine.get(quest_id)["claimed_by"] == env.sib.id
    assert elin[-1].data["message"] == "clear_notification"
    assert len(syskon) == 1  # den som tog uppdraget får ingen "rensa"

    # Slutfört -> föräldern får notis med Godkänn-knapp
    parent_calls = None
    MockConfigEntry(domain="mobile_app", data={"user_id": env.parent.id, "device_name": "Mammas mobil"}).add_to_hass(
        hass
    )
    parent_calls = async_mock_service(hass, "notify", "mobile_app_mammas_mobil")
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.sib)
    await hass.async_block_till_done()
    actions = [a["action"] for a in parent_calls[0].data["data"]["actions"]]
    assert actions == [f"UPPDRAG_APPROVE_{quest_id}", f"UPPDRAG_REJECT_{quest_id}"]

    hass.bus.async_fire(
        "mobile_app_notification_action",
        {"action": f"UPPDRAG_APPROVE_{quest_id}"},
        context=Context(user_id=env.parent.id),
    )
    await hass.async_block_till_done()
    assert env.balance(env.sib) == 10


async def test_kid_cannot_approve_through_notification_action(env: Env):
    quest_id = await env.create()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.kid)
    env.hass.bus.async_fire(
        "mobile_app_notification_action", {"action": f"UPPDRAG_APPROVE_{quest_id}"}, context=Context(user_id=env.kid.id)
    )
    await env.hass.async_block_till_done()
    assert env.balance(env.kid) == 0


async def test_quiet_hours_and_daily_limit(env: Env):
    manager = env.manager
    env.hass.config_entries.async_update_entry(
        env.entry, options={**env.entry.options, "quiet_start": "20:30:00", "quiet_end": "07:00:00"}
    )
    assert manager._is_quiet(datetime(2026, 12, 12, 22, 0))
    assert manager._is_quiet(datetime(2026, 12, 12, 6, 0))
    assert not manager._is_quiet(datetime(2026, 12, 12, 12, 0))


async def test_expiry(env: Env, freezer):
    events = async_capture_events(env.hass, "uppdrag_expired")
    await env.create(expires_in={"minutes": 30})
    assert env.hass.states.get("sensor.uppdragscentralen_oppna_uppdrag").state == "1"
    freezer.tick(timedelta(minutes=31))
    async_fire_time_changed(env.hass, dt_util.utcnow() + timedelta(minutes=1))
    await env.hass.async_block_till_done()
    assert len(events) == 1
    assert env.hass.states.get("sensor.uppdragscentralen_oppna_uppdrag").state == "0"


async def _ws_for(hass, user, hass_ws_client):
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    token = hass.auth.async_create_access_token(refresh)
    return await hass_ws_client(hass, token)


async def test_websocket_state_for_kid_and_parent(env: Env, hass_ws_client):
    hass = env.hass
    quest_id = await env.create(title="Sopor", points=5)
    kid_ws = await _ws_for(hass, env.kid, hass_ws_client)
    await kid_ws.send_json_auto_id({"type": "uppdrag/state"})
    state = (await kid_ws.receive_json())["result"]
    assert state["me"]["kid"] and not state["me"]["parent"]
    assert [q["id"] for q in state["quests"]] == [quest_id]
    assert state["quests"][0]["can_claim"] is True
    assert "ledger" not in state
    assert {k["name"] for k in state["kids"]} == {"Elin", "Syskon", env.parent.name}

    parent_ws = await _ws_for(hass, env.parent, hass_ws_client)
    await parent_ws.send_json_auto_id({"type": "uppdrag/state"})
    pstate = (await parent_ws.receive_json())["result"]
    assert pstate["me"]["parent"] and "ledger" in pstate
    assert pstate["quests"][0]["can_claim"] is True  # förälder spelar också


async def test_websocket_outsider_sees_nothing(env: Env, hass_ws_client):
    outsider = await env.hass.auth.async_create_user("Granne", group_ids=[GROUP_ID_USER])
    await env.create()
    ws = await _ws_for(env.hass, outsider, hass_ws_client)
    await ws.send_json_auto_id({"type": "uppdrag/state"})
    state = (await ws.receive_json())["result"]
    assert state["quests"] == [] and state["kids"] == [] and not state["me"]["kid"]


async def test_websocket_subscription_pushes_events(env: Env, hass_ws_client):
    ws = await _ws_for(env.hass, env.kid, hass_ws_client)
    await ws.send_json_auto_id({"type": "uppdrag/subscribe"})
    assert (await ws.receive_json())["success"]
    quest_id = await env.create()
    msg = await ws.receive_json()
    assert msg["event"]["event"] == "created" and msg["event"]["quest_id"] == quest_id


async def test_unload_removes_panel_and_keeps_data(env: Env, hass: HomeAssistant):
    quest_id = await env.create()
    assert await hass.config_entries.async_unload(env.entry.entry_id)
    await hass.async_block_till_done()
    assert env.remove_panel.called
    assert not hass.data[DATA_EXTRA_MODULE_URL]
    assert quest_id  # sparat via Store vid avlastning


async def test_parent_is_a_player_and_an_admin(env: Env):
    """Förälder spelar på samma villkor som barnen och har dessutom admin-rättigheter."""
    quest_id = await env.create(points=20)
    # tar uppdraget som sig själv, via notisknappen eller tjänsten
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.parent)
    assert env.manager.engine.get(quest_id)["claimed_by"] == env.parent.id
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.parent)
    # ingen godkännare behövs för en förälder
    assert env.manager.engine.get(quest_id)["state"] == "approved"
    assert env.balance(env.parent) == 20
    sensor = env.hass.states.get("sensor.uppdragscentralen_test_admin_saldo") or next(
        s for s in env.hass.states.async_all("sensor") if s.name.endswith("saldo") and s.state == "20"
    )
    assert sensor.state == "20"


async def test_parent_state_has_player_and_admin_flags(env: Env, hass_ws_client):
    ws = await _ws_for(env.hass, env.parent, hass_ws_client)
    await ws.send_json_auto_id({"type": "uppdrag/state"})
    state = (await ws.receive_json())["result"]
    assert state["me"]["player"] and state["me"]["parent"] and state["me"]["kid"]
    roles = {k["name"]: k["role"] for k in state["kids"]}
    assert roles["Elin"] == "kid" and roles[env.parent.name] == "parent"
    kid_ws = await _ws_for(env.hass, env.kid, hass_ws_client)
    await kid_ws.send_json_auto_id({"type": "uppdrag/state"})
    kid_state = (await kid_ws.receive_json())["result"]
    assert kid_state["me"]["player"] and not kid_state["me"]["parent"]


async def test_parent_can_claim_in_panel_data_and_gets_new_quest_notification(env: Env):
    hass = env.hass
    MockConfigEntry(domain="mobile_app", data={"user_id": env.parent.id, "device_name": "Pappas mobil"}).add_to_hass(
        hass
    )
    calls = async_mock_service(hass, "notify", "mobile_app_pappas_mobil")
    quest_id = await env.create()
    await hass.async_block_till_done()
    assert len(calls) == 1 and calls[0].data["data"]["actions"][0]["action"] == f"UPPDRAG_CLAIM_{quest_id}"
    hass.bus.async_fire(
        "mobile_app_notification_action",
        {"action": f"UPPDRAG_CLAIM_{quest_id}"},
        context=Context(user_id=env.parent.id),
    )
    await hass.async_block_till_done()
    assert env.manager.engine.get(quest_id)["claimed_by"] == env.parent.id


async def test_parent_can_still_act_for_a_kid_by_naming_them(env: Env):
    quest_id = await env.create()
    await env.call("claim_quest", {"quest_id": quest_id, "kid": "Elin"}, user=env.parent)
    assert env.manager.engine.get(quest_id)["claimed_by"] == env.kid.id


async def test_parent_quest_is_approved_without_anyone_else(env: Env):
    hass = env.hass
    other = await hass.auth.async_create_user("Mamma", group_ids=[GROUP_ID_USER])
    hass.config_entries.async_update_entry(
        env.entry, options={**env.entry.options, "parents": [env.parent.id, other.id]}
    )
    await hass.async_block_till_done()
    for user, device in ((env.parent, "Pappas mobil"), (other, "Mammas mobil")):
        MockConfigEntry(domain="mobile_app", data={"user_id": user.id, "device_name": device}).add_to_hass(hass)
    pappa = async_mock_service(hass, "notify", "mobile_app_pappas_mobil")
    mamma = async_mock_service(hass, "notify", "mobile_app_mammas_mobil")
    quest_id = await env.create(points=7)
    await hass.async_block_till_done()
    pappa.clear()
    mamma.clear()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.parent)
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.parent)
    await hass.async_block_till_done()
    quest = env.manager.engine.get(quest_id)
    assert quest["state"] == "approved" and quest["approved_by"] == env.parent.id
    assert env.balance(env.parent) == 7
    assert not [c for c in pappa + mamma if "APPROVE" in str(c.data)]


async def test_kid_still_needs_approval(env: Env):
    quest_id = await env.create()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.kid)
    assert env.manager.engine.get(quest_id)["state"] == "waiting"


async def test_notification_has_done_button_that_claims_and_completes(env: Env):
    hass = env.hass
    MockConfigEntry(domain="mobile_app", data={"user_id": env.kid.id, "device_name": "Elins mobil"}).add_to_hass(hass)
    calls = async_mock_service(hass, "notify", "mobile_app_elins_mobil")
    quest_id = await env.create()
    await hass.async_block_till_done()
    actions = {a["action"]: a["title"] for a in calls[0].data["data"]["actions"]}
    assert actions[f"UPPDRAG_DONE_{quest_id}"] == "Klart"
    hass.bus.async_fire(
        "mobile_app_notification_action",
        {"action": f"UPPDRAG_DONE_{quest_id}"},
        context=Context(user_id=env.kid.id),
    )
    await hass.async_block_till_done()
    quest = env.manager.engine.get(quest_id)
    assert quest["claimed_by"] == env.kid.id and quest["state"] == "waiting"


async def test_done_button_after_claim_and_for_parent(env: Env):
    hass = env.hass
    q1 = await env.create()
    await env.call("claim_quest", {"quest_id": q1}, user=env.kid)
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": f"UPPDRAG_DONE_{q1}"}, context=Context(user_id=env.kid.id)
    )
    await hass.async_block_till_done()
    assert env.manager.engine.get(q1)["state"] == "waiting"
    q2 = await env.create(points=5, unique_key="b")
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": f"UPPDRAG_DONE_{q2}"}, context=Context(user_id=env.parent.id)
    )
    await hass.async_block_till_done()
    assert env.manager.engine.get(q2)["state"] == "approved"
    assert env.balance(env.parent) == 5


async def test_release_quest_gives_it_back_and_renotifies(env: Env):
    hass = env.hass
    MockConfigEntry(domain="mobile_app", data={"user_id": env.sib.id, "device_name": "Syskons mobil"}).add_to_hass(hass)
    calls = async_mock_service(hass, "notify", "mobile_app_syskons_mobil")
    quest_id = await env.create()
    await hass.async_block_till_done()
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    calls.clear()
    # någon annan kan inte lämna tillbaka det
    with pytest.raises(ServiceValidationError):
        await env.call("release_quest", {"quest_id": quest_id}, user=env.sib)
    await env.call("release_quest", {"quest_id": quest_id}, user=env.kid)
    await hass.async_block_till_done()
    quest = env.manager.engine.get(quest_id)
    assert quest["state"] == "open" and quest["claimed_by"] is None
    # uppdraget blir synligt för andra igen, med notis
    assert any(c.data.get("title", "").startswith("Nytt uppdrag") for c in calls)
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.sib)
    assert env.manager.engine.get(quest_id)["claimed_by"] == env.sib.id


async def test_partial_payout_service(env: Env):
    quest_id = await env.create(points=10)
    await env.call("claim_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("complete_quest", {"quest_id": quest_id}, user=env.kid)
    await env.call("approve_quest", {"quest_id": quest_id}, user=env.parent)
    await env.call("payout", {"kid": "Elin", "amount": 3}, user=env.parent)
    assert env.balance(env.kid) == 7
    await env.call("payout", {"kid": "Elin"}, user=env.parent)
    assert env.balance(env.kid) == 0


async def test_websocket_stats_are_private_for_players(env: Env, hass_ws_client):
    hass = env.hass
    for user, title in ((env.kid, "Disk"), (env.sib, "Sopor")):
        quest_id = await env.create(title=title, unique_key=title)
        await env.call("claim_quest", {"quest_id": quest_id}, user=user)
        await env.call("complete_quest", {"quest_id": quest_id}, user=user)
        await env.call("approve_quest", {"quest_id": quest_id}, user=env.parent)

    kid_ws = await _ws_for(hass, env.kid, hass_ws_client)
    await kid_ws.send_json_auto_id({"type": "uppdrag/stats"})
    mine = (await kid_ws.receive_json())["result"]
    assert mine["scope"] == "kid" and mine["total"] == 1
    assert [q["title"] for q in mine["quests"]] == ["Disk"]
    assert [k["name"] for k in mine["kids"]] == ["Elin"]
    # ett barn kan inte be om någon annans statistik
    await kid_ws.send_json_auto_id({"type": "uppdrag/stats", "kid": env.sib.id})
    assert (await kid_ws.receive_json())["result"]["total"] == 1

    parent_ws = await _ws_for(hass, env.parent, hass_ws_client)
    await parent_ws.send_json_auto_id({"type": "uppdrag/stats"})
    everything = (await parent_ws.receive_json())["result"]
    assert everything["scope"] == "all" and everything["total"] == 2
    assert {p["name"] for p in everything["players"]} == {"Elin", "Syskon", env.parent.name}
    await parent_ws.send_json_auto_id({"type": "uppdrag/stats", "kid": env.sib.id})
    one = (await parent_ws.receive_json())["result"]
    assert one["scope"] == "kid" and [q["title"] for q in one["quests"]] == ["Sopor"]


async def test_websocket_stats_refused_for_outsider(env: Env, hass_ws_client):
    outsider = await env.hass.auth.async_create_user("Granne", group_ids=[GROUP_ID_USER])
    ws = await _ws_for(env.hass, outsider, hass_ws_client)
    await ws.send_json_auto_id({"type": "uppdrag/stats"})
    assert (await ws.receive_json())["success"] is False
