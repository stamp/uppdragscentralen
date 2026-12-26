import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "uppdrag"))

import engine as e  # noqa: E402
import stats  # noqa: E402

T0 = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)  # måndag
STO = ZoneInfo("Europe/Stockholm")


def done(eng, title, kid, created, claimed, completed, points=10):
    quest, _ = eng.create(title, points, created)
    eng.claim(quest["id"], kid, claimed)
    eng.complete(quest["id"], kid, completed)
    eng.approve(quest["id"], "parent", completed + timedelta(minutes=1))
    return quest


class History(unittest.TestCase):
    def test_approve_records_history_that_survives_prune(self):
        eng = e.QuestEngine(tz=STO)
        done(eng, "Disk", "a", T0, T0 + timedelta(minutes=5), T0 + timedelta(minutes=15))
        row = eng.data["history"][0]
        self.assertEqual((row["title"], row["kid"], row["duration"], row["reaction"]), ("Disk", "a", 600, 300))
        eng.prune(T0 + timedelta(days=60))
        self.assertEqual(eng.data["quests"], {})
        self.assertEqual(len(eng.data["history"]), 1)

    def test_instant_done_has_no_duration(self):
        eng = e.QuestEngine(tz=STO)
        done(eng, "Disk", "a", T0, T0 + timedelta(minutes=5), T0 + timedelta(minutes=5, seconds=2))
        row = eng.data["history"][0]
        self.assertIsNone(row["duration"])
        self.assertIsNone(row["reaction"])

    def test_backfill_from_existing_approved_quests(self):
        eng = e.QuestEngine(tz=STO)
        done(eng, "Disk", "a", T0, T0 + timedelta(minutes=1), T0 + timedelta(minutes=11))
        data = eng.data
        data["history"] = []
        again = e.QuestEngine(data, tz=STO)
        self.assertEqual(len(again.data["history"]), 1)
        e.QuestEngine(data, tz=STO)  # ingen dubblering
        self.assertEqual(len(data["history"]), 1)

    def test_history_is_capped(self):
        eng = e.QuestEngine(tz=STO)
        for i in range(stats.MAX_HISTORY + 5):
            done(eng, f"Q{i}", "a", T0, T0 + timedelta(minutes=1), T0 + timedelta(minutes=2))
        self.assertEqual(len(eng.data["history"]), stats.MAX_HISTORY)


class Compute(unittest.TestCase):
    def setUp(self):
        self.eng = e.QuestEngine(tz=STO)
        # Elin: 10 och 20 min. Syskon: 30 min. Måndag respektive tisdag.
        done(self.eng, "Disk", "elin", T0, T0 + timedelta(minutes=2), T0 + timedelta(minutes=12))
        done(
            self.eng,
            "Disk",
            "elin",
            T0 + timedelta(days=1),
            T0 + timedelta(days=1, minutes=4),
            T0 + timedelta(days=1, minutes=24),
        )
        done(self.eng, "Disk", "syskon", T0, T0 + timedelta(minutes=10), T0 + timedelta(minutes=40))
        done(self.eng, "Sopor", "syskon", T0, T0 + timedelta(minutes=1), T0 + timedelta(minutes=1, seconds=5), points=5)
        self.now = T0 + timedelta(days=2)

    def test_per_quest_and_per_kid(self):
        out = stats.compute(self.eng.data["history"], self.now, STO)
        self.assertEqual(out["total"], 4)
        self.assertEqual(out["points"], 35)
        disk = next(q for q in out["quests"] if q["title"] == "Disk")
        self.assertEqual(disk["count"], 3)
        self.assertEqual(disk["avg_seconds"], 20 * 60)  # (10 + 20 + 30) / 3
        self.assertEqual(disk["median_seconds"], 20 * 60)
        self.assertEqual((disk["best_seconds"], disk["best_kid"]), (10 * 60, "elin"))
        by_kid = {r["kid"]: r for r in disk["per_kid"]}
        self.assertEqual(by_kid["elin"]["count"], 2)
        self.assertEqual(by_kid["elin"]["avg_seconds"], 15 * 60)
        self.assertEqual(by_kid["syskon"]["avg_seconds"], 30 * 60)
        sopor = next(q for q in out["quests"] if q["title"] == "Sopor")
        self.assertEqual(sopor["count"], 1)
        self.assertIsNone(sopor["avg_seconds"])  # klart direkt: ingen tid att visa
        kids = {k["kid"]: k for k in out["kids"]}
        self.assertEqual(kids["elin"]["count"], 2)
        self.assertEqual(kids["syskon"]["favorites"][0]["title"], "Disk")

    def test_weekday_and_weeks(self):
        out = stats.compute(self.eng.data["history"], self.now, STO)
        self.assertEqual(out["weekday"][:3], [3, 1, 0])  # tre på måndagen, en på tisdagen
        self.assertEqual(len(out["weeks"]["starts"]), 8)
        self.assertEqual(out["weeks"]["per_kid"]["elin"][-1], 2)
        self.assertEqual(out["weeks"]["per_kid"]["syskon"][-1], 2)

    def test_only_kid_limits_everything(self):
        out = stats.compute(self.eng.data["history"], self.now, STO, only_kid="syskon")
        self.assertEqual(out["total"], 2)
        self.assertEqual({k["kid"] for k in out["kids"]}, {"syskon"})
        self.assertEqual({r["kid"] for q in out["quests"] for r in q["per_kid"]}, {"syskon"})

    def test_empty(self):
        out = stats.compute([], self.now, STO)
        self.assertEqual((out["total"], out["quests"], out["kids"]), (0, [], []))


if __name__ == "__main__":
    unittest.main()
