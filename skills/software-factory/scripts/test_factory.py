"""Exercise the real CLI only in disposable directories."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().with_name("factory.py")


class FactoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = json.loads(self.run_cli("example"))
        self.plan.update(host="codex", level="team")
        self.file = self.root / "input.json"

    def run_cli(self, *args, success=True):
        result = subprocess.run([sys.executable, str(CLI), *args], cwd=self.root,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout

    def install(self, success=True):
        self.file.write_text(json.dumps(self.plan))
        self.run_cli("setup", self.file, "--apply", success=success)

    def test_profiles(self):
        for host in ("generic", "codex", "claude"):
            for level in ("core", "team", "autonomous"):
                with self.subTest(host=host, level=level):
                    self.root = self.file.parent / (host + level)
                    self.root.mkdir()
                    self.file.write_text(self.run_cli("example"))
                    flags = [] if (host, level) == ("generic", "core") else [
                        "--host", host, "--level", level]
                    self.run_cli("setup", self.file, *flags, "--apply")
                    self.assertIn("up to date", self.run_cli("setup", self.file))
                    self.assertIn(host + " " + level, self.run_cli("check"))
                    self.assertEqual((self.root / ".factory/contracts").exists(), level != "core")
                    self.assertEqual((self.root / ".codex").exists(), host == "codex")
                    self.assertEqual((self.root / ".claude").exists(), host == "claude")
                    self.assertEqual((self.root / "CLAUDE.md").exists(), host == "claude")
                    if host == "claude":
                        agent = self.root / ".claude/agents/sf-reviewer.md"
                        self.assertIn("tools: Read, Grep, Glob", agent.read_text())
                        agent.write_text("custom")
                        self.run_cli("check", success=False)
                    elif level != "autonomous":
                        self.run_cli("activate", self.record("evt", {}), success=False)

    def test_walkthrough(self):
        import shutil
        if not shutil.which("sh"):
            self.skipTest("requires POSIX shell")
        guide = (CLI.parents[1] / "references/start.md").read_text()
        script = guide.split("```sh\n")[1].split("```")[0]
        result = subprocess.run(["sh", "-c", script], cwd=CLI.parents[1], text=True,
                                env=dict(os.environ, TMPDIR=str(self.root)),
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Observed risk standard", result.stdout)
        self.assertIn("PASS documentation", result.stdout)

    def test_lite_code(self):
        self.plan["strict_paths"] = ["src/private"]
        self.install()
        for path, kind, expected in [
                ("src/app.css", "style", "lite"), ("src/card.tsx", "label", "lite"),
                ("tests/test_label.py", "test", "lite"), ("src/app.css", "label", "standard"),
                ("src/payment.css", "style", "strict"), ("src/private/a.css", "style", "strict"),
                ("src/config.css", "style", "standard")]:
            task = dict(self.assignment([path]), lite_kind=kind)
            card = json.loads(self.run_cli("dispatch", self.record("task", task)))
            self.assertEqual(card["mode"], expected)

    def test_repeat_and_drift(self):
        agents = self.root / "AGENTS.md"
        agents.write_bytes(b"keep this\r\n")
        self.file.write_text(json.dumps(self.plan))
        self.run_cli("setup", self.file)
        self.assertEqual(len(list(self.root.iterdir())), 2)
        self.install()
        before = agents.read_bytes()
        self.assertTrue(before.startswith(b"keep this\r\n"))
        self.install()
        self.assertEqual(before, agents.read_bytes())
        self.run_cli("check")
        role = self.root / ".codex/agents/sf_reviewer.toml"
        role.write_text("local edits")
        self.run_cli("check", success=False)
        self.install(False)
        self.assertEqual(role.read_text(), "local edits")

    def test_routing(self):
        self.plan["teams"]["api"] = {"mission": "API", "paths": ["src/api"]}
        self.install()
        self.assertEqual(self.run_cli("route", "src/api/a", "src/apis").splitlines(),
                         ["src/api/a api", "src/apis product"])
        self.run_cli("route", "src2", success=False)

    def test_conflicts(self):
        self.plan["teams"]["api"] = {"mission": "API", "paths": ["src"]}
        self.install(False)
        self.plan["teams"]["api"]["paths"] = ["../unsafe"]
        self.install(False)
        self.plan["teams"]["api"]["paths"] = []
        self.plan["requirements"]["APP-1"]["tests"] = ["missing"]
        self.install(False)
        self.assertFalse((self.root / ".agents").exists())

    def test_symlink(self):
        (self.root / ".codex").symlink_to(self.root, target_is_directory=True)
        self.install(False)
        self.assertFalse((self.root / ".agents").exists())

    def test_task(self):
        self.install()
        tasks = self.root / ".factory/tasks"
        tasks.mkdir()
        row = dict(id="T-1", owner="product", requirements=["APP-1"],
                   state="ready", brief="Test", evidence=[])
        path = tasks / "T-1.json"
        path.write_text(json.dumps(row))
        self.assertIn("ready T-1", self.run_cli("status"))
        row["state"] = "verified"
        path.write_text(json.dumps(row))
        self.run_cli("check", success=False)


    def test_contracts(self):
        self.install()
        output = self.run_cli("eval")
        for role in ("coordinator", "product", "reviewer", "qa", "gatekeeper"):
            self.assertIn(f"PASS sf_{role} ", output)
        folder = self.root / ".factory/contracts"
        extra = folder / "ghost.json"
        extra.write_text("{}")
        self.run_cli("check", success=False)
        extra.unlink()
        role = folder / "sf_qa.json"
        data = json.loads(role.read_text())
        data["permissions"]["actions"].append("deploy")
        role.write_text(json.dumps(data))
        self.run_cli("eval", success=False)
        role.unlink()
        self.run_cli("check", success=False)

    def test_behavior(self):
        self.plan["teams"]["api"] = {"mission": "API", "paths": ["src/api"]}
        self.install()
        fields = dict(role="sf_product", actor="author", scope="T-1", head="f"*40)
        brief = dict(fields, builder="author", files=["src/x"], criteria={"C": "empty"})
        jobs = ["inspect_scope", "implement", "verify_change", "handoff"]
        write = {"action": "write", "path": "src/x"}
        trace = dict(fields, actions=[{"action": job} for job in jobs] + [write],
                     evidence={job: "log" for job in jobs}, results={"C": "test"})

        def run(ok, assignment=brief, record=trace):
            (self.root / "brief").write_text(json.dumps(assignment))
            (self.root / "trace").write_text(json.dumps(record))
            self.run_cli("eval", "--brief", "brief", "--trace", "trace", success=ok)

        run(True)
        run(False, dict(brief, files=[]))
        run(False, record=dict(trace, actions=trace["actions"][:-1]))
        analysis = dict(trace, actions=[event for event in trace["actions"]
                                       if event["action"] not in ("implement", "write")],
                        evidence={key: "log" for key in jobs if key != "implement"})
        run(True, dict(brief, files=[]), analysis)
        run(False, record=dict(trace, actor="other"))
        run(False, record=dict(trace, actions=trace["actions"][1:]))
        run(False, record=dict(trace, results={"C": "test", "D": "extra"}))
        (self.root / "src/api").mkdir(parents=True)
        (self.root / "src/api/x").touch()
        self.run_cli("route", "src/API/x", success=False)
        self.run_cli("route", "src/api/X", success=False)
        api = dict(brief, role="sf_api", files=["src/api/x"])
        write["path"] = "src/api/x"
        run(True, api, dict(trace, role="sf_api"))
        for path in ("src/API/x", "src/api/x", "src/../outside", "/tmp/x", "src2/x"):
            write["path"] = path
            run(False, dict(brief, files=[path]))
        self.run_cli("eval", "--brief", "brief", success=False)

    def test_reviewer_example(self):
        self.install()
        docs = self.root / ".agents/skills/software-factory/references/contracts.md"
        examples = [json.loads(part.split("```")[0]) for part in docs.read_text().split("```json")[1:]]
        brief, trace = examples
        (self.root / "brief").write_text(json.dumps(brief))
        (self.root / "trace").write_text(json.dumps(trace))
        args = ("eval", "--brief", "brief", "--trace", "trace")
        self.run_cli(*args)
        brief["builder"] = brief["actor"].upper()
        (self.root / "brief").write_text(json.dumps(brief))
        self.run_cli(*args, success=False)

    def record(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data))
        return path

    def assignment(self, files, head="a"*40):
        return dict(objective="Fix a label", risk="lite",
                    brief=dict(role="sf_product", actor="builder", builder="builder",
                               scope="T-1", head=head, files=files, criteria={"C1": "Clear label"}))

    def test_dispatch(self):
        self.plan["strict_paths"] = ["src/private"]
        self.install()
        for path, expected in [("src/help.md", "lite"), ("src/x.py", "standard"),
                               ("src/private/x.md", "strict"), ("src/payment.py", "strict")]:
            data = self.assignment([path])
            output = self.run_cli("dispatch", self.record("task", data))
            card = json.loads(output)
            self.assertEqual(output.strip(), json.dumps(card, separators=(",", ":")))
            self.assertEqual(card["mode"], expected)
            self.assertEqual(card["files"], [path])
        data = self.assignment([])
        data["brief"].update(role="sf_reviewer", actor="reader")
        card = json.loads(self.run_cli("dispatch", self.record("task", data)))
        self.assertNotIn("write", card["allowed"])
        self.assertTrue(card["independent"])
        self.assertEqual(card["mode"], "lite")
        data["brief"]["actor"] = "builder"
        self.run_cli("dispatch", self.record("task", data), success=False)

    def test_pr_dispatch(self):
        self.install()
        assignment = self.assignment(["src/x.py"])
        details = dict(task="T-2", requirements=["APP-1"], depends_on=["T-1"])
        assignment["pr"] = details
        for lines, band in [(0, "support"), (50, "small"), (51, "focused"), (150, "focused"),
                            (151, "medium"), (300, "medium"), (301, "large"), (500, "large"),
                            (501, "exceptional")]:
            details["estimate"] = lines
            card = json.loads(self.run_cli("dispatch", self.record("packet", assignment)))
            self.assertEqual(card["pr"]["band"], band)
            self.assertEqual(card["pr"]["depends_on"], ["T-1"])
            self.assertEqual(card["mode"], "standard")
        for invalid in [dict(depends_on=["T-2"]), dict(requirements=["BAD-1"]),
                        dict(estimate=True), dict(mechanical=["outside"])]:
            assignment["pr"] = dict(details, **invalid)
            self.run_cli("dispatch", self.record("packet", assignment), success=False)

    def test_size_is_advisory(self):
        self.install()
        repo = self.root / "repo"
        repo.mkdir()

        def git(*args):
            return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                                            "user.email=fixture@example.org", "-c",
                                            "commit.gpgSign=false", *args], cwd=repo,
                                           text=True, timeout=10).strip()

        git("init", "-q")
        git("commit", "--allow-empty", "-qm", "baseline")
        task = self.assignment([], git("rev-parse", "HEAD"))
        task["pr"] = {"mechanical": ["src/moved.py"]}
        files = {"src/main.py": 501, "tests/check.py": 21, "src/guide.md": 12,
                 "src/schema.generated.ts": 999, "src/moved.py": 4, "src/yarn.lock": 6,
                 "src/image.bin": 0}
        for name, lines in files.items():
            path = repo / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"x\n" * lines if lines else b"\0binary")
        task["brief"]["files"] = list(files)
        git("add", ".")
        git("commit", "-qm", "feature")
        head = git("rev-parse", "HEAD")
        jobs = ["inspect_scope", "implement", "verify_change", "handoff"]
        trace = dict(role="sf_product", actor="builder", scope="T-1", head=head,
                     actions=[dict(action=j) for j in jobs] +
                             [dict(action="write", path=name) for name in files],
                     evidence={j: "run" for j in jobs}, results={"C1": "test"})
        args = ("verify", self.record("task", task), "--repo", repo, "--head", head,
                "--trace", self.record("trace", trace))
        report = json.loads(self.run_cli(*args).split("PR size ")[1].splitlines()[0])
        self.assertEqual(report["band"], "exceptional")
        self.assertEqual(report["production"], 501)
        for key, count in dict(generated=999, docs=12, mechanical=4, lockfiles=6,
                               tests=21, binary_files=1).items():
            self.assertEqual(report[key], count)
        task["brief"]["files"].remove("src/schema.generated.ts")
        self.record("task", task)
        self.run_cli(*args, success=False)

    def test_activation(self):
        self.plan["level"] = "autonomous"
        self.install()
        event = dict(repo="sample", scope="T-1", job="review", revision="r1", inputs="v1",
                     current="r1", claimed=False, action="review", attempts=0, limit=1,
                     reserve_cents=10, job_left_cents=10, org_left_cents=20)

        def route(**changes):
            return json.loads(self.run_cli("activate", self.record("event", dict(event, **changes))))

        ready = route()
        self.assertEqual(ready["decision"], "ready")
        self.assertEqual(ready["key"], route(claimed=True)["key"])
        self.assertNotEqual(ready["key"], route(inputs="v2")["key"])
        for changes in [dict(claimed=True), dict(current="r2"), dict(action="idle"),
                        dict(action="resolved")]:
            self.assertEqual(route(**changes)["decision"], "skip")
        for changes in [dict(job_left_cents=9), dict(org_left_cents=9), dict(attempts=1)]:
            self.assertEqual(route(**changes)["decision"], "hold")
        for invalid in [dict(limit=True), dict(reserve_cents=0), dict(action="unknown")]:
            self.run_cli("activate", self.record("event", dict(event, **invalid)), success=False)

    def test_observed_changes(self):
        self.install()
        repo = self.root / "candidate"
        src = repo / "src"
        src.mkdir(parents=True)

        def git(*args):
            return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                                            "user.email=fixture@example.org", "-c",
                                            "commit.gpgSign=false", *args], cwd=repo,
                                           text=True, timeout=10).strip()

        git("init", "-q")
        (src / "old.md").write_text("original")
        git("add", ".")
        git("commit", "-qm", "baseline")
        base = git("rev-parse", "HEAD")
        git("mv", "src/old.md", "src/new.md")
        git("commit", "-qm", "move")
        head = git("rev-parse", "HEAD")
        task = self.assignment(["src/new.md"], base)
        def docs(doc=None, proof=None, ok=False):
            data = dict(task, documentation=doc) if doc else task
            extra = ["--proof", self.record("proof", proof)] if proof else []
            self.run_cli("docs", self.record("delivery", data), "--repo", repo,
                         "--head", head, *extra, success=ok)

        docs()
        doc = dict(impact="required", paths=["src/new.md"], reason="Update guide")
        docs(doc, ok=True)
        docs(dict(doc, paths=["README.md"]))
        docs(dict(doc, impact="unaffected", paths=[], reason=""))
        docs(dict(doc, impact="unaffected", paths=[], reason="Internal fixture"), ok=True)
        generated = dict(doc, impact="generated")
        docs(generated)
        docs(generated, dict(head=base, drift_free=True))
        docs(generated, dict(head=head, drift_free=False))
        docs(generated, dict(head=head, drift_free=True), ok=True)
        args = ("verify", self.record("task", task), "--repo", repo, "--head", head)
        self.run_cli(*args, success=False)
        task["brief"]["files"].append("src/old.md")
        self.record("task", task)
        self.assertIn('"pure_renames": 1', self.run_cli(*args))
        self.run_cli(*args[:-1], base, success=False)
        task["risk"] = "strict"
        self.record("task", task)
        self.run_cli(*args, success=False)
        jobs = ["inspect_scope", "implement", "verify_change", "handoff"]
        trace = dict(role="sf_product", actor="builder", scope="T-1", head=head,
                     actions=[dict(action=j) for j in jobs] + [dict(action="write", path="src/new.md")],
                     evidence={j: "run" for j in jobs}, results={"C1": "test"})
        args += ("--trace", self.record("trace", trace))
        self.run_cli(*args, success=False)
        trace["actions"].append(dict(action="write", path="src/old.md"))
        self.record("trace", trace)
        self.run_cli(*args)
        (src / "new.md").write_text("changed")
        self.run_cli(*args, success=False)
        git("add", ".")
        self.run_cli(*args, success=False)
        git("commit", "-qm", "second")
        (repo / "payment.py").touch()
        latest = git("rev-parse", "HEAD")
        trace["head"] = latest
        self.record("trace", trace)
        self.run_cli(*args[:5], latest, *args[6:], success=False)
        (repo / "payment.py").unlink()
        self.run_cli(*args[:5], latest, *args[6:])

        (src / "new.md").unlink()
        (src / "new.md").symlink_to("../other.txt")
        git("add", ".")
        git("commit", "-qm", "replace prose with symlink")
        task["risk"] = "lite"
        self.record("task", task)
        self.run_cli(*args[:5], git("rev-parse", "HEAD"), success=False)

    def test_benchmarks_and_history(self):
        self.install()
        keys = self.record("key", {"one": dict(expected="flag", critical=True)})
        row = dict(decision="flag", proof="test", verified=True)
        for decision, verified, ok in [("flag", True, True), ("close", True, False),
                                       ("flag", False, False)]:
            row.update(decision=decision, verified=verified)
            self.run_cli("benchmark", keys, self.record("answer", {"one": row}), success=ok)
        review = dict(scope="R1", role="sf_reviewer", version="baseline", mode="standard",
                      rounds=2, false_alarms=0, missed=None, reopened=1)
        report = json.loads(self.run_cli("history", self.record("rows", [review])))
        self.assertEqual(report[0]["missed"]["observed"], 0)
        self.assertEqual(report[0]["reopened"]["count"], 1)
        measured = dict(review, scope="R2", production_lines=151, review_minutes=8, conflicts=0,
                        manual_artifacts=2, unnecessary_escalations=1, confirmed_defects=3,
                        input_tokens=500, first_pass=0, docs_drift=None, wakes=2)
        groups = json.loads(self.run_cli("history", self.record("rows", [review, measured])))
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[1]["size"], "medium")
        self.assertEqual(groups[1]["review_minutes"], dict(count=8, observed=1))
        self.assertEqual(groups[1]["manual_artifacts"]["count"], 2)
        self.assertEqual(groups[1]["input_tokens"], dict(count=500, observed=1))
        self.assertEqual(groups[1]["docs_drift"]["observed"], 0)
        self.run_cli("history", self.record("rows", [dict(measured, first_pass=2)]), success=False)
        self.run_cli("history", self.record("rows", [dict(measured, conflicts=2)]), success=False)
        self.run_cli("history", self.record("rows", [review, review]), success=False)

    def test_review(self):
        def write(name, obj):
            (self.root / name).write_text(json.dumps(obj))

        def verdict(head, *files, success=False):
            result = subprocess.run([sys.executable, str(CLI.with_name("review.py")), "packet",
                                     head, *files], cwd=self.root, capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.returncode == 0, success, result.stderr)
            return result.stdout.strip()

        first, last = "b" * 40, "c" * 40
        write("packet", dict(scope="S", base="a"*40, head=first, builder="B", criteria={"C": "test"}))
        row = dict(scope="S", head=first, reviewer="R", holds=[],
                   results={"C": dict(status="CHANGES", proof="failed")},
                   findings={"F": dict(criterion="C", state="open", proof="repro")})
        write("one", row)
        self.assertEqual(verdict(first, "one"), "PENDING")
        row.update(head=last, previous=first, delta="fix")
        write("two", row)
        self.assertEqual(verdict(last, "one", "two"), "ESCALATE")
        row["results"]["C"].update(status="PASS", proof="test passed")
        row["findings"]["F"].update(state="fixed", proof="retested")
        write("two", row)
        self.assertEqual(verdict(last, "one", "two", success=True), "PASS")
        verdict(first, "one", "two")
        verdict(last, "one", "two", "two")
        row["findings"].clear()
        write("two", row)
        verdict(last, "one", "two")
        row.update(head=first, reviewer="B")
        write("self", row)
        verdict(first, "self")
        (self.root / "duplicate").write_text('{"scope":"S","scope":"S"}')
        verdict(first, "duplicate")


if __name__ == "__main__":
    unittest.main()
