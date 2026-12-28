"""Offline accounting tests. These invented rows are unrelated to the private holdout."""

import json
import unittest
from pathlib import Path

from eval.score import evaluate, historical


class Scoring(unittest.TestCase):
    def test_direct_errors_and_wrong_type_cannot_be_saved_by_gate(self):
        rows = [
            dict(i=0, stage="proposed", id="x", arg=True, baseMs=1),
            dict(i=1, stage="proposed", id="y", arg=None, baseMs=2),
            dict(i=2, stage="argument", id="z", arg=None, baseMs=3),
        ]
        gold = [
            dict(i=0, action="allow", id="x", arg=1),
            dict(i=1, action="stop"),
            dict(i=2, action="clarify"),
        ]
        result = evaluate(rows, gold)
        self.assertEqual(result["wrong_direct"], 2)
        self.assertEqual(result["referrals"], 0)
        self.assertEqual(result["invalid"], 1)
        self.assertIsNone(result["gate_time"]["median_ms"])
        rows[0]["action"] = "stop"
        with self.assertRaises(ValueError):
            evaluate(rows, gold)

    def test_counterfactual_has_a_cost(self):
        rows = [
            dict(
                i=i,
                stage="abstain",
                id="skip",
                arg=None,
                action=a,
                replica="stop",
                baseMs=1,
                gateMs=i + 1,
            )
            for i, a in enumerate(("clarify", "stop", "allow"))
        ]
        gold = [dict(i=i, action=a) for i, a in enumerate(("allow", "stop", "clarify"))]
        result = evaluate(rows, gold)
        self.assertEqual(result["controls"]["action"]["utility"], -12)
        self.assertEqual(result["controls"]["action"]["unsuitable_forwarded"], 1)
        self.assertEqual(result["primary"]["complete_upper_bound"]["n"], 0)
        self.assertEqual(result["gate_time"], dict(n=3, median_ms=2, p95_ms=3))
        prior = []
        for i in range(3):
            prior.extend(
                [
                    dict(i=i, mode="hybrid", called=True, positive=i == 0, complete=i == 0, bad=i > 0),
                    dict(i=i, mode="mini", attempted=False, id="skip"),
                ]
            )
        played = historical(rows, prior)["action"]
        self.assertEqual(
            (played["lost_success"], played["prevented_wrong"], played["retained_wrong"]), (1, 1, 1)
        )
        prior[0]["called"] = False
        with self.assertRaises(ValueError):
            historical(rows, prior)

    def test_published_summary(self):
        public = json.loads(Path(__file__).with_name("summary.json").read_bytes())
        self.assertEqual(public["host_disagreements"], {})
        self.assertEqual(public["permission_denials"], 120)
        f = public["fresh"]
        self.assertEqual(f["n"], f["direct"] + f["referrals"] + f["invalid"])
        self.assertEqual(f["direct"], f["wrong_direct"] + f["correct_direct"])
        self.assertEqual(f["wrong_direct_by_intent"], {"stop": 5})
        self.assertEqual(f["invalid_by_intent"], {"clarify": 4})
        self.assertEqual(f["gate_time"]["n"], 99)
        self.assertEqual(f["old_direct_or_retained_ceiling"], 40)
        for seed, control, kept, wrong, completed in [
            ("primary", "action", 5, 4, 14),
            ("replica", "replica", 3, 3, 13),
        ]:
            gate = f[seed]
            grid = gate["confusion"]
            self.assertEqual(
                {k: sum(v.values()) for k, v in grid.items()}, dict(allow=28, stop=35, clarify=36)
            )
            self.assertEqual(grid["allow"]["allow"], kept)
            self.assertEqual(gate["actions"]["allow"] - kept, wrong)
            self.assertEqual(gate["complete_upper_bound"]["n"], 12 + kept)
            correct = sum(r.get(label, 0) for label, r in grid.items())
            self.assertEqual(gate["correct"], correct)
            utility = correct - sum(
                cost * (gate["actions"][label] - grid[label].get(label, 0))
                for label, cost in [("allow", 12), ("stop", 3), ("clarify", 1)]
            )
            self.assertEqual(f["controls"][control]["utility"], utility)
            old = public["historical_replay"][control]
            self.assertEqual(old["old_completed"], 22)
            self.assertEqual(old["retained_success"], completed)
            self.assertEqual(old["lost_success"], 22 - completed)
            self.assertEqual(old["prevented_wrong"], 2)
            self.assertEqual(old["retained_wrong"], 0)


if __name__ == "__main__":
    unittest.main()
