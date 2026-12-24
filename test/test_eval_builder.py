"""Exercise the offline commands using only files installed by the CLI."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstalledEvalBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        subprocess.run(["node", ROOT / "bin/wavestack.mjs", "install", "eval-builder", "--dir", "skills"],
                       cwd=cls.root, check=True, stdout=subprocess.PIPE)
        cls.skill = cls.root / "skills/eval-builder"
        cls.script = cls.skill / "scripts/evals.py"
        cls.cases = cls.skill / "templates/cases.jsonl"
        cls.base = cls.skill / "templates/baseline.jsonl"
        cls.candidate = cls.skill / "templates/candidate.jsonl"

    def check(self, status, *args):
        result = subprocess.run([sys.executable, "-I", "-B", self.script, *args],
                                cwd=self.root, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        self.assertNotIn("private-canary", result.stderr + result.stdout)
        if status == 2:
            self.assertTrue(result.stderr)
            self.assertFalse(result.stdout)
        else:
            return json.loads(result.stdout)

    def fixture(self, data):
        path = self.root / "trial.jsonl"
        path.write_text(data)
        return path

    def test_installed_guide_and_worked_example(self):
        skills = json.loads((ROOT / "evals/interface.json").read_text())["skills"]
        spec = skills["eval-builder"]
        self.assertEqual(skills["evals"], {**spec, "alias_of": "eval-builder"})
        self.assertIn(f'  version: "{spec["version"]}"', (self.skill / "SKILL.md").read_text().splitlines())
        for command in spec["commands"]:
            subprocess.run([sys.executable, "-I", "-B", self.script, command, "--help"],
                           check=True, stdout=subprocess.PIPE, timeout=10)
        for doc in self.skill.rglob("*.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                self.assertTrue((doc.parent / ref).is_file(), ref)
        self.assertEqual(self.check(0, "validate", self.cases)["cases"], 3)
        self.assertEqual(self.check(0, "run", self.cases, self.candidate)["passed"], 3)
        self.assertEqual(self.check(1, "run", self.cases, self.base)["critical_failures"], ["consent"])
        report = self.check(0, "compare", self.cases, self.base, self.candidate)
        self.assertEqual(report["gains"], ["consent"])
        self.assertEqual(report["losses"], [])

    def test_losses_survive_equal_totals_and_reordering(self):
        candidate = self.fixture('{"id":"handoff","passed":false,"evidence":"private-canary"}\n'
                                 '{"id":"consent","output":false}\n{"id":"route","output":"AP"}')
        report = self.check(1, "compare", self.cases, self.base, candidate)
        self.assertEqual(report["gains"], ["consent"])
        self.assertEqual(report["losses"], ["handoff"])
        self.check(1, "compare", self.cases, self.base, self.base)

    def test_error_is_a_failed_attempt(self):
        candidate = self.fixture(self.candidate.read_text().replace('"output":false', '"error":"private-canary"'))
        report = self.check(1, "compare", self.cases, self.base, candidate)
        self.assertEqual(report["candidate"]["errors"], ["consent"])
        self.assertEqual(report["gains"], [])

    def test_json_equality_preserves_precision_and_types(self):
        cases = self.root / "numbers.jsonl"
        cases.write_text('{"id":"x","input":null,"accept":[{"a":1,"b":[0.123456789123456789]}]}')
        for number, status in [("1.0", 0), ("true", 1), ("1.00000000000000001", 1)]:
            row = '{"id":"x","output":{"b":[0.123456789123456789],"a":' + number + '}}'
            self.check(status, "run", cases, self.fixture(row))

    def test_invalid_cases(self):
        self.check(2, "validate", self.root / "private-canary" / "cases.jsonl")
        for raw in ["", "null", self.cases.read_text() * 2, self.cases.read_text().replace('"AP"', 'NaN'),
                    '{"id":"a","input":1,"accept":[]}', '{"id":"a","input":1,"rubric":" "}',
                    '{"id":"x","input":1,"accept":[0],"critical":"false"}',
                    '{"id":"x","id":"y","input":1,"accept":[0]}']:
            with self.subTest(raw=raw):
                self.check(2, "validate", self.fixture(raw))

    def test_unmatched_or_self_graded_submissions(self):
        valid = self.candidate.read_text()
        first = valid.splitlines()[0]
        for raw in [first, valid + first, valid + '{"id":"extra","output":1}',
                    valid.replace('"output":false', '"passed":true,"evidence":"claim"'),
                    valid.replace('"passed":true', '"passed":"false"'),
                    valid.replace('"evidence":', '"unverified":')]:
            with self.subTest(raw=raw):
                self.check(2, "compare", self.cases, self.base, self.fixture(raw))

    def test_audit_exposes_both_grader_errors_without_leaking_values(self):
        cases = self.root / "review.jsonl"
        cases.write_text('{"id":"route","input":0,"accept":["hold","ship"]}')
        controls = self.fixture('{"id":"route","valid":["hold","private-canary"],'
                                '"faults":{"early":"ship","wrong-team":"finance"}}')
        result = self.check(1, "audit", cases, controls)
        self.assertEqual(result["failed"], ["route"])
        self.assertEqual(result["checks"]["route"], dict(
            reserve=False, rejected=[2], escaped=["early"], caught=["wrong-team"]))
        self.assertIsNone(result["swap"])

    def test_exact_controls_preserve_decimal_precision_and_types(self):
        cases = self.root / "precision.jsonl"
        cases.write_text('{"id":"fine","input":1,"accept":[1,1.00000000000000001]}')
        controls = self.fixture('{"id":"fine","valid":[1.0,1.00000000000000001],'
                                '"faults":{"below":0.99999999999999999,"above":1.00000000000000002,"bool":true}}')
        result = self.check(0, "audit", cases, controls)
        self.assertEqual(result["covered"], 3)
        self.assertIsNone(result["swap"])

    def test_swap_protects_critical_cases_and_unique_catches(self):
        cases = self.root / "select.jsonl"
        hits = {"keep": ["a"], "old": ["a", "b"], "loss": ["c", "d", "e"],
                "small": ["b", "c"], "best": ["b", "c", "d"]}
        cases.write_text("".join(json.dumps(dict(id=k, input=k, accept=[0], critical=k == "keep")) + "\n"
                                 for k in hits))

        def controls(selected):
            return self.fixture("".join(json.dumps(dict(id=k, valid=[0], reserve=k not in selected,
                                                        faults=dict.fromkeys(v, 1))) + "\n"
                                        for k, v in hits.items()))

        first = self.check(0, "audit", cases, controls({"keep", "old"}))
        self.assertEqual(first["covered"], 2)
        self.assertEqual(first["swap"], dict(remove="old", add="best", gain=["c", "d"]))
        again = self.check(0, "audit", cases, controls({"keep", "best"}))
        self.assertEqual(again["covered"], 4)
        self.assertIsNone(again["swap"])

    def test_audit_preserves_the_last_example_in_each_group(self):
        cases = self.root / "groups.jsonl"
        cases.write_text('{"id":"a","input":1,"accept":[0]}\n{"id":"b","input":2,"accept":[0]}')
        active = dict(id="a", valid=[0], faults={"x": 1}, groups=["weekend", "online"])
        spare = dict(id="b", valid=[0], faults={"x": 1, "y": 2}, reserve=True)
        for groups, improves in [([], False), (["online"], False), (active["groups"], True)]:
            spare["groups"] = groups
            controls = self.fixture(json.dumps(active) + "\n" + json.dumps(spare))
            result = self.check(0, "audit", cases, controls)
            self.assertEqual(bool(result["swap"]), improves)

    def test_audit_rejects_incomplete_or_misleading_controls(self):
        cases = self.root / "incomplete.jsonl"
        cases.write_text('{"id":"x","input":1,"accept":[1,2],"critical":true}')
        valid = dict(id="x", valid=[1, 2], faults={"round": 3})
        for change in [dict(id="y"), dict(valid=[]), dict(valid=[1, 1]), dict(faults={}), dict(groups=[1]),
                       dict(reserve=True), dict(reserve="false"), dict(faults={"private-canary!":1})]:
            self.check(2, "audit", cases, self.fixture(json.dumps(valid | change)))
        self.check(2, "audit", self.cases, self.fixture('{"id":"handoff","valid":[1],"faults":{"x":2}}'))
