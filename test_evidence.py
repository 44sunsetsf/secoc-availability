import unittest

import pilot


class PilotChecks(unittest.TestCase):
    def test_split(self):
        rows = list(pilot.tasks())
        self.assertEqual(len(rows), 144)
        for meta, _, gold in rows:
            self.assertNotIn(str(meta["period_ms"]), meta["references"].split())
            self.assertEqual(
                len(meta["references"].split()), 3 if meta["arm"] == "other_periods" else 0
            )

    def test_boundaries(self):
        r = dict(base=25, candidate=25, lost=5)
        self.assertEqual([pilot.label(r, 5, x) for x in pilot.QUESTIONS], ["A", "A", "B"])
        r.update(base=250, candidate=25.001, lost=6)
        self.assertEqual([pilot.label(r, 5, x) for x in pilot.QUESTIONS], ["B", "C", "A"])

    def test_scores(self):
        m = pilot.evaluate()
        self.assertEqual([r["alone"][0] for r in m], [7, 2, 15])
        self.assertEqual([r["context"][0] for r in m], [8, 6, 13])

    def test_remapping(self):
        for (_, text, gold), (meta, flipped, same) in zip(pilot.tasks(), pilot.tasks(True)):
            self.assertEqual(gold, same)
            self.assertNotEqual(text, flipped)
            self.assertEqual(pilot.swap(flipped, meta["field"]), text)
        self.assertEqual([r["context"][0] for r in pilot.evaluate(True)], [10, 8, 15])


if __name__ == "__main__":
    unittest.main()
