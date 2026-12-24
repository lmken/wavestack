"""Run with python3 -B -m unittest discover -s evals/eval-builder."""

import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from score import ferry, radio, score


HERE = Path(__file__).resolve().parent


def example():
    return json.loads((HERE / "task.md").read_text().split("```json")[1].split("```")[0])


class PolicyTests(unittest.TestCase):
    def test_ferry(self):
        for minutes, cents in [(29, 0), (30, 975), (59, 975), (60, 1951), (119, 1951), (120, 3903)]:
            self.assertEqual(ferry(minutes=minutes, fare=3903, seat=900)[0], cents)
        self.assertEqual(ferry(28, True, True, 120, 9000, 500)[0], 9500)
        self.assertEqual(ferry(29, True, False, 120, 9000, 500)[0], 0)
        self.assertEqual(ferry(28, False, True, 120, 9000, 500)[0], 0)
        self.assertEqual(ferry(minutes=30, fare=1999)[0], 0)
        self.assertEqual(ferry(minutes=30, fare=2000)[0], 500)
        self.assertEqual(ferry(minutes=60, fare=12000)[0], 5000)

    def test_radio(self):
        for weekday, order, expected in [
            (False, "world local weather arts guest", True),
            (False, "local arts guest weather sport", True),
            (True, "world local weather traffic guest", True),
            (True, "world local weather guest traffic", False),
            (False, "world local weather traffic guest", False),
            (False, "world guest weather local arts", False),
            (False, "local weather sport arts guest", False),
            (False, "local weather music guest music", False),
            (False, "", False),
        ]:
            self.assertEqual(radio(weekday, order.split())[0], expected, order)

    def test_faults_are_detectable_and_distinct(self):
        claims = itertools.product((0, 28, 29, 31), (True, False), (True, False),
                                   (29, 30, 59, 60, 119, 120),
                                   (100, 500, 1000, 1999, 2000, 9999, 30000), (0, 253))
        segments = "local world weather traffic guest arts sport music".split()
        orders = itertools.chain(itertools.permutations(segments, 4),
                                 itertools.permutations(segments, 5),
                                 itertools.permutations(segments, 6),
                                 ["local weather music music sport".split()])
        programs = itertools.product((True, False), orders)
        for evaluate, rows, count in [(ferry, claims, 21), (radio, programs, 20)]:
            hits = {name: set() for name in evaluate()[1]}
            for i, row in enumerate(rows):
                truth, outcomes = evaluate(*row)
                for name, value in outcomes.items():
                    if value != truth:
                        hits[name].add(i)
            self.assertTrue(all(hits.values()))
            self.assertEqual(len({frozenset(indices) for indices in hits.values()}), count)


class ScoringTests(unittest.TestCase):
    def test_prompt_example(self):
        result = score(example())
        self.assertEqual(result["ferry"]["detected"], 1)
        self.assertEqual(result["radio"]["detected"], 2)
        self.assertEqual(result["score"], 7.38)

    def test_wrong_labels_and_repeated_inputs(self):
        data = example()
        data["radio"][0]["accept"] = False
        data["radio"].append(data["radio"][0] | {"accept": True})
        section = score(data)["radio"]
        self.assertEqual(section["mislabeled"], [{"case": 1, "correct": True}])
        self.assertEqual(section["duplicates"], [3])
        self.assertEqual(section["detected"], 1)
        self.assertEqual(section["score"], 0)

    def test_penalty_and_budget(self):
        data = example()
        data["radio"].append(data["radio"][1])
        self.assertEqual(score(data)["radio"]["score"], 1.67)
        data["radio"] *= 5
        result = score(data)
        self.assertEqual(result["radio"]["score"], 0)
        self.assertIn("error", result["radio"])
        self.assertEqual(result["ferry"]["score"], 4.76)

    def test_schema(self):
        data = example()
        data["ferry"] = [data["ferry"][0] | item for item in
                         ({"days": False}, {"seat": -1}, {"fare": 2.0}, {"note": ""})]
        data["radio"] = [None, {"weekday": False, "order": ["unknown"], "accept": False}]
        result = score(data)
        self.assertEqual(result["ferry"]["invalid"], [1, 2, 3, 4])
        self.assertEqual(result["radio"]["invalid"], [1, 2])
        self.assertEqual(result["score"], 0)

    def test_cli_continues_after_invalid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            bad, good = (Path(folder) / name for name in ("bad.json", "good.json"))
            bad.write_text('{"radio":[],"radio":[],"ferry":[]}', encoding="utf-8")
            good.write_text(json.dumps(example()), encoding="utf-8")
            run = subprocess.run([sys.executable, "-B", HERE / "score.py", bad, good],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            first, second = map(json.loads, run.stdout.splitlines())
            self.assertIn("error", first)
            self.assertEqual(second["score"], 7.38)


if __name__ == "__main__":
    unittest.main()
