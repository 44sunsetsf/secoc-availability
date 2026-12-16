"""Checks that the numbers quoted in README.md and 中文导览.md match the data."""

import csv
import unittest

import explore
import figures


class ReadmeNumbers(unittest.TestCase):
    def test_paired_counts(self):
        counts = figures.paired_counts()
        self.assertEqual(
            {a: n for a, (n, _) in counts.items()},
            {"A1": 77, "A2": 0, "A2+adv": 84, "A3": 0, "A3+adv": 1095, "A4": 1755},
        )
        self.assertTrue(all(total == 2016 for _, total in counts.values()))

    def test_budget_outcomes(self):
        out = figures.budget_outcomes(10)
        self.assertEqual(sum(o["fixed"] + o["over"] for o in out.values()), 37)
        self.assertEqual(sum(o["fixed"] for o in out.values()), 32)
        self.assertEqual({a: o["over"] for a, o in out.items() if o["over"]}, {"A4": 5})
        self.assertTrue(all(sum(o.values()) == 14 for o in out.values()))

    def test_example_run(self):
        with (figures.DATA / "paired.csv").open() as f:
            r = next(x for x in csv.DictReader(f) if (x["target"], x["attack"], x["sample"]) == ("SAE_A0", "A1", "97"))
        self.assertEqual((r["received_gap_ms"], r["accepted_gap_ms"], r["rejections"]), ("20.444", "955.35", "187"))

    def test_restart_best_case(self):
        cells = figures.read("cells.csv")
        stuck = {r["target"] for r in cells if r["attack"] == "A4" and r["cm"] == "base" and float(r["period_ms"]) == 5}
        for t in stuck:
            best = min(float(r["max_ms"]) for r in cells if r["target"] == t and r["attack"] == "A4")
            base = next(float(r["max_ms"]) for r in cells if r["target"] == t and r["attack"] == "A4" and r["cm"] == "base")
            self.assertTrue(55 < best < 56 and 1000 < base < 1001, (t, best, base))

    def test_small_shares_come_from_fast_busy_runs(self):
        with (figures.DATA / "paired.csv").open() as f:
            longer = [r for r in csv.DictReader(f) if r["attack"] in ("A1", "A2+adv") and float(r["delta_ms"]) > 0]
        self.assertEqual(len(longer), 77 + 84)
        self.assertTrue(all(float(r["period_ms"]) == 5 and int(r["sample"]) >= 96 for r in longer))

    def test_borderline_cases(self):
        slow = [
            float(r["max_ms"]) - 10 * float(r["period_ms"])
            for r in figures.read("cells.csv")
            if r["cm"] == "base" and float(r["max_ms"]) > 10 * float(r["period_ms"])
        ]
        self.assertEqual(sum(x < 0.5 for x in slow), 3)
        self.assertTrue(all(x < 0.5 or x > 100 for x in slow))

    def test_fixes_table(self):
        cells = figures.read("cells.csv")
        fits = lambda r: float(r["max_ms"]) <= 10 * float(r["period_ms"])
        slow = {(r["target"], r["attack"]) for r in cells if r["cm"] == "base" and not fits(r)}

        def fixers(attack):
            n = len({t for t, a in slow if a == attack})
            done = {}
            for r in cells:
                if (r["target"], r["attack"]) in slow and r["attack"] == attack and r["cm"] != "base" and fits(r):
                    done.setdefault((r["cm"], r["step"]), set()).add(r["target"])
            return {k for k, v in done.items() if len(v) == n}, done

        bits = {("C1+C4", b) for b in ("3", "4", "5", "6", "8")}
        self.assertEqual(fixers("A3")[0], bits | {("C4", "0")})
        self.assertEqual(fixers("A3+adv")[0], bits)
        for a in ("A1", "A2+adv"):
            full = fixers(a)[0]
            self.assertTrue({("C2", "1"), ("C2", "2"), ("C2", "3"), ("C5", "0"), ("C5", "10")} <= full)
            self.assertNotIn(("C5", "50"), full)
        partial = fixers("A4")[1]
        self.assertEqual(len(partial[("C5", "0")]), 6)
        self.assertEqual(len(partial[("C5", "10")]), 6)
        self.assertTrue(all(len(partial[("C3", s)]) == 3 and partial[("C3", s)] <= partial[("C5", "0")] for s in ("500", "200", "100", "50")))

    def test_full_frame_cost(self):
        cells = figures.read("cells.csv")
        pick = lambda cm, step: next(r for r in cells if (r["target"], r["attack"], r["cm"], r["step"]) == ("SAE_C2", "A1", cm, step))
        base, eight = pick("base", ""), pick("C1", "8")
        self.assertEqual((base["mac_bits"], eight["mac_bits"]), ("28", "22"))
        self.assertAlmostEqual(float(eight["p_forge"]) / float(base["p_forge"]), 64)

    def test_every_setting_has_a_name(self):
        cms = {r["cm"] for r in figures.read("cells.csv")}
        self.assertEqual(cms, set(explore.SETTINGS))


class QuotedText(unittest.TestCase):
    """The pages quote the numbers checked above; keep text and data in step."""

    def test_readme(self):
        text = (figures.HERE / "README.md").read_text()
        for s in ("294,624 runs", "2,046 combinations", "955 ms", "187 genuine", "20 ms", "1,095 of 2,016",
                  "4.2% of runs", "3.8% of runs", "87%", "37 of the 84", "32 of them",
                  "three of them by less than half a millisecond", "476 of 600", "all 600", "under 0.8 ms",
                  "about 55 ms", "23 alternatives", "fixed all 8", "fixed 6 of the 11", "fixed 3 of those 6",
                  "64 times"):
            self.assertIn(s, text)

    def test_chinese_guide(self):
        text = (figures.HERE / "中文导览.md").read_text()
        for s in ("294,624", "2,046", "955 毫秒", "187 条", "20 毫秒", "1,095", "4.2%", "3.8%", "87%",
                  "37 个", "不到半毫秒", "32 个", "476 个", "600 个", "0.8 毫秒", "约 55 毫秒", "23 种",
                  "全部 8 条", "6 条", "其中 3 条", "64 倍"):
            self.assertIn(s, text)


if __name__ == "__main__":
    unittest.main()
