import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "uppdrag"))

import engine as e  # noqa: E402

T0 = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
STO = ZoneInfo("Europe/Stockholm")


def make():
    return e.QuestEngine(tz=STO)


class QuestFlow(unittest.TestCase):
    def test_create_validates(self):
        eng = make()
        with self.assertRaises(e.QuestError):
            eng.create("", 5, T0)
        with self.assertRaises(e.QuestError):
            eng.create("x", 0, T0)
        with self.assertRaises(e.QuestError):
            eng.create("x", 5, T0, verify={"entity_id": "binary_sensor.a"})

    def test_unique_key_dedupes_active_only(self):
        eng = make()
        q1, new1 = eng.create("Disk", 10, T0, unique_key="disk")
        q2, new2 = eng.create("Disk", 10, T0, unique_key="disk")
        self.assertTrue(new1)
        self.assertFalse(new2)
        self.assertEqual(q1["id"], q2["id"])
        eng.cancel(q1["id"], "", T0)
        _, new3 = eng.create("Disk", 10, T0, unique_key="disk")
        self.assertTrue(new3)

    def test_first_come_first_served(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0)
        eng.claim(q["id"], "a", T0)
        with self.assertRaises(e.QuestError) as ctx:
            eng.claim(q["id"], "b", T0)
        self.assertEqual(ctx.exception.code, "not_open")

    def test_eligibility_and_expiry(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0, kids=["a"], expires_at=T0 + timedelta(minutes=30))
        with self.assertRaises(e.QuestError) as ctx:
            eng.claim(q["id"], "b", T0)
        self.assertEqual(ctx.exception.code, "not_eligible")
        with self.assertRaises(e.QuestError) as ctx:
            eng.claim(q["id"], "a", T0 + timedelta(minutes=31))
        self.assertEqual(ctx.exception.code, "expired")
        self.assertEqual(len(eng.expire(T0 + timedelta(minutes=31))), 1)
        self.assertEqual(q["state"], e.EXPIRED)

    def test_parent_approval_path_awards_points(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0)
        eng.claim(q["id"], "a", T0)
        eng.complete(q["id"], "a", T0)
        self.assertEqual(q["state"], e.WAITING)
        self.assertEqual(eng.balance("a"), 0)
        eng.approve(q["id"], "parent", T0)
        self.assertEqual(eng.balance("a"), 10)
        with self.assertRaises(e.QuestError):
            eng.approve(q["id"], "parent", T0)  # inga dubbla poäng

    def test_reject_returns_to_kid(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0)
        eng.claim(q["id"], "a", T0)
        eng.complete(q["id"], "a", T0)
        eng.reject(q["id"], "Kolla botten", T0)
        self.assertEqual(q["state"], e.CLAIMED)
        self.assertEqual(q["reject_count"], 1)
        eng.complete(q["id"], "a", T0)
        eng.approve(q["id"], "parent", T0)
        self.assertEqual(eng.balance("a"), 10)

    def test_release_returns_quest_to_open(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0)
        eng.claim(q["id"], "a", T0)
        with self.assertRaises(e.QuestError):
            eng.release(q["id"], "b", T0)  # inte din
        eng.release(q["id"], "a", T0)
        self.assertEqual(q["state"], e.OPEN)
        self.assertIsNone(q["claimed_by"])
        self.assertIsNone(q["claimed_at"])
        eng.claim(q["id"], "b", T0)  # någon annan kan ta det
        eng.complete(q["id"], "b", T0)
        with self.assertRaises(e.QuestError):
            eng.release(q["id"], "b", T0)  # väntar på godkännande: går inte att lämna

    def test_partial_payout(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0)
        eng.claim(q["id"], "a", T0)
        eng.complete(q["id"], "a", T0)
        eng.approve(q["id"], "parent", T0)
        eng.payout("a", 4, T0)
        self.assertEqual(eng.balance("a"), 6)
        with self.assertRaises(e.QuestError):
            eng.payout("a", 7, T0)
        eng.payout("a", None, T0)
        self.assertEqual(eng.balance("a"), 0)

    def test_wrong_kid_cannot_complete(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0)
        eng.claim(q["id"], "a", T0)
        with self.assertRaises(e.QuestError):
            eng.complete(q["id"], "b", T0)


class Verification(unittest.TestCase):
    verify = {"entity_id": "binary_sensor.disk_door", "state": "on"}

    def test_sensor_after_claim_auto_approves(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0, verify=self.verify)
        eng.claim(q["id"], "a", T0)
        _, entry = eng.on_verified(q["id"], T0 + timedelta(minutes=2))
        self.assertIsNotNone(entry)
        self.assertEqual(q["approved_by"], "sensor")
        self.assertEqual(eng.balance("a"), 10)

    def test_sensor_while_waiting_auto_approves(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0, verify=self.verify)
        eng.claim(q["id"], "a", T0)
        eng.complete(q["id"], "a", T0)
        _, entry = eng.on_verified(q["id"], T0)
        self.assertIsNotNone(entry)

    def test_sensor_before_claim_requires_parent(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0, verify=self.verify)
        _, entry = eng.on_verified(q["id"], T0)
        self.assertIsNone(entry)
        self.assertEqual(q["state"], e.OPEN)
        eng.claim(q["id"], "a", T0 + timedelta(minutes=1))
        self.assertTrue(eng.verified_before_claim(q))
        eng.complete(q["id"], "a", T0 + timedelta(minutes=2))
        self.assertEqual(q["state"], e.WAITING)
        self.assertEqual(eng.balance("a"), 0)

    def test_final_quest_ignores_sensor(self):
        eng = make()
        q, _ = eng.create("Disk", 10, T0, verify=self.verify)
        eng.cancel(q["id"], "", T0)
        self.assertEqual(eng.on_verified(q["id"], T0), (None, None))


class Ledger(unittest.TestCase):
    def earn(self, eng, kid, points, when):
        q, _ = eng.create("x", points, when)
        eng.claim(q["id"], kid, when)
        eng.approve(q["id"], "p", when)

    def test_payout_and_adjust(self):
        eng = make()
        self.earn(eng, "a", 30, T0)
        eng.payout("a", 10, T0)
        self.assertEqual(eng.balance("a"), 20)
        self.assertEqual(eng.xp("a"), 30)  # utbetalning sänker inte XP
        eng.payout("a", None, T0)
        self.assertEqual(eng.balance("a"), 0)
        with self.assertRaises(e.QuestError):
            eng.payout("a", None, T0)
        with self.assertRaises(e.QuestError):
            eng.adjust("a", -1, "", T0)
        eng.adjust("a", 5, "Bonus", T0)
        self.assertEqual(eng.balance("a"), 5)

    def test_payout_more_than_balance_fails(self):
        eng = make()
        self.earn(eng, "a", 10, T0)
        with self.assertRaises(e.QuestError):
            eng.payout("a", 11, T0)

    def test_streak_uses_local_days(self):
        eng = make()
        # 23:30 UTC = 00:30 lokal tid nästa dag (CET) – ska räknas som den dagen
        for d in (9, 10, 11):
            self.earn(eng, "a", 5, datetime(2026, 12, d, 12, 0, tzinfo=UTC))
        self.assertEqual(eng.streak("a", datetime(2026, 12, 12, 9, 0, tzinfo=UTC)), 3)
        self.assertEqual(eng.streak("a", datetime(2026, 12, 14, 9, 0, tzinfo=UTC)), 0)
        # 22:30 UTC = 23:30 lokalt den 11:e, 12:00 UTC = 13:00 lokalt den 12:e -> två olika dagar
        self.earn(eng, "b", 5, datetime(2026, 12, 11, 22, 30, tzinfo=UTC))
        self.earn(eng, "b", 5, datetime(2026, 12, 12, 12, 0, tzinfo=UTC))
        self.assertEqual(eng.streak("b", datetime(2026, 12, 12, 13, 0, tzinfo=UTC)), 2)
        # 23:30 UTC den 11:e = 00:30 lokalt den 12:e -> samma lokala dag som posten kl 12:00
        self.earn(eng, "c", 5, datetime(2026, 12, 11, 23, 30, tzinfo=UTC))
        self.earn(eng, "c", 5, datetime(2026, 12, 12, 12, 0, tzinfo=UTC))
        self.assertEqual(eng.streak("c", datetime(2026, 12, 12, 13, 0, tzinfo=UTC)), 1)

    def test_levels(self):
        self.assertEqual(e.level_info(0)["level"], 1)
        self.assertEqual(e.level_info(25)["level"], 2)
        self.assertEqual(e.level_info(99)["level"], 2)
        self.assertEqual(e.level_info(100)["level"], 3)
        info = e.level_info(900)
        self.assertEqual((info["level"], info["rank"]), (7, "Rymdkapten"))
        self.assertEqual(info["xp_into"], 0)

    def test_family_goal_counts_since_set(self):
        eng = make()
        self.earn(eng, "a", 10, T0)
        eng.set_goal("family", "Pizza", 100, T0 + timedelta(hours=1))
        self.earn(eng, "a", 7, T0 + timedelta(hours=2))
        self.earn(eng, "b", 3, T0 + timedelta(hours=3))
        self.assertEqual(eng.family_parts(["a", "b"]), {"a": 7, "b": 3})

    def test_push_limit(self):
        eng = make()
        self.assertTrue(eng.push_allowed("a", "2026-12-12", 2))
        self.assertTrue(eng.push_allowed("a", "2026-12-12", 2))
        self.assertFalse(eng.push_allowed("a", "2026-12-12", 2))
        self.assertTrue(eng.push_allowed("a", "2026-12-13", 2))
        self.assertTrue(eng.push_allowed("a", "2026-12-13", 0))

    def test_prune_keeps_balance_and_xp(self):
        eng = make()
        for i in range(e.MAX_LEDGER + 50):
            eng.data["ledger"].append(
                {
                    "id": str(i),
                    "ts": iso(T0 + timedelta(minutes=i)),
                    "kid": "a",
                    "delta": 1,
                    "kind": "earn",
                    "quest_id": None,
                    "note": "",
                }
            )
        eng.data["ledger"].append(
            {"id": "p", "ts": iso(T0), "kid": "a", "delta": -10, "kind": "payout", "quest_id": None, "note": ""}
        )
        before = (eng.balance("a"), eng.xp("a"))
        eng.prune(T0 + timedelta(days=1))
        self.assertLess(len(eng.data["ledger"]), e.MAX_LEDGER + 50)
        self.assertEqual((eng.balance("a"), eng.xp("a")), before)

    def test_prune_removes_old_final_quests(self):
        eng = make()
        q, _ = eng.create("x", 5, T0)
        eng.cancel(q["id"], "", T0)
        eng.prune(T0 + timedelta(days=e.KEEP_FINAL_DAYS + 1))
        self.assertNotIn(q["id"], eng.data["quests"])


def iso(dt):
    return e.iso(dt)


if __name__ == "__main__":
    unittest.main()
