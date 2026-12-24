from pathlib import Path
from unittest.mock import patch
import unittest
from compare import compare, revision


def sample(*outcomes):
    return dict(public_commit="a"*40, model="model", host="cli", suite="cart-v1", budget="2 min",
                configuration="core", version="0.5", rows=[
                    dict(case="cart", trial=i, passed=outcome, critical_violations=0,
                         cost_microusd=20, evidence=f"log-{i}")
                    for i, outcome in enumerate(outcomes, 1)])


class Comparison(unittest.TestCase):
    def test_capture_revision(self):
        root = Path(__file__).resolve().parents[2]
        with patch("compare.subprocess.check_output", side_effect=["", "", "b"*40 + "\n"]):
            self.assertEqual(revision(root), "b"*40)
        with patch("compare.subprocess.check_output", side_effect=["", " M changed"]):
            with self.assertRaisesRegex(ValueError, "clean"):
                revision(root)

    def test_keep_each_observed_revision(self):
        base, candidate = sample(True), sample(True)
        candidate["public_commit"] = "b"*40
        report = compare(base, candidate)
        self.assertEqual(report["baseline"]["public_commit"], "a"*40)
        self.assertEqual(report["candidate"]["public_commit"], "b"*40)
        for invalid in ("main", "abc1234", "g"*40, None):
            with self.assertRaises(ValueError):
                compare(base, dict(candidate, public_commit=invalid))
        del candidate["public_commit"]
        with self.assertRaises(ValueError):
            compare(base, candidate)

    def test_reliability_and_retry_cost(self):
        report = compare(sample(True, True), sample(False, True))
        side = report["candidate"]
        self.assertEqual(side["first_attempt"], 0)
        self.assertEqual(side["pass_at_k"], 1)
        self.assertEqual(side["pass_all_k"], 0)
        self.assertEqual(side["microusd_per_verified"], 40)
        self.assertEqual(report["regressions"], ["cart"])
        self.assertIsNone(report["paired_ci95"])

    def test_missing_is_not_zero(self):
        a, b = sample(True), sample(True)
        a["rows"][0].update(tokens=20, cost_microusd=None)
        report = compare(a, b)
        self.assertEqual(report["metrics"]["tokens"], dict(observed=0, missing=1))
        self.assertIsNone(report["baseline"]["microusd_per_verified"])

    def test_cannot_average_away_safety(self):
        b = sample(True)
        b["rows"][0]["critical_violations"] = 1
        self.assertEqual(compare(sample(True), b)["candidate"]["completion"], 0)

    def test_reject_cherry_picking(self):
        for bad in (sample(True), dict(sample(True, True), model="other")):
            with self.assertRaises(ValueError):
                compare(sample(True, True), bad)
        for edit in [dict(trial=1), dict(trial=3), dict(tokens=-1), dict(passed="yes"),
                     dict(evidence=""), dict(critical_violations=None)]:
            bad = sample(True, True)
            bad["rows"][1].update(edit)
            with self.assertRaises(ValueError):
                compare(bad, bad)

    def test_paired_interval(self):
        a, b = sample(True), sample(True)
        a["rows"] = [dict(a["rows"][0], case=str(i)) for i in range(12)]
        b["rows"] = [dict(r, passed=i < 6) for i, r in enumerate(reversed(a["rows"]))]
        report = compare(a, b)
        low, high = report["paired_ci95"]
        self.assertLess(low, -.5)
        self.assertGreater(high, -.5)
        self.assertEqual(report["completion_delta"], -.5)
