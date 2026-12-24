"""Offline Software Factory regression scenarios. No model calls."""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/software-factory/scripts"))
import activation
import contracts
import factory
import review
import workflow


def scenarios(cls, rows):
    """Give each scenario a selectable test name and an independent result."""
    for name, *args in rows:
        def run(self, params=args):
            self.exercise(*params)
        setattr(cls, "test_" + name, run)


class Decision(unittest.TestCase):
    def exercise(self, path, kind, expected):
        plan = dict(factory.EXAMPLE, strict_paths=["src/session"])
        brief = dict(role="sf_product", actor="dev", builder="dev", scope="change",
                     head="a"*40, files=[path], criteria={"APP-1": "Preserve empty state"})
        task = dict(brief=brief, risk="lite", objective="Fix empty label", lite_kind=kind)
        card = workflow.dispatch(plan, factory.policies(plan)["sf_product"], task, factory.local)
        self.assertEqual(card["mode"], expected)


scenarios(Decision, [
    ("copy", "src/guide.md", None, "lite"),
    ("spacing", "src/card.css", "style", "lite"),
    ("label", "src/card.tsx", "label", "lite"),
    ("unapproved_component", "src/card.tsx", None, "standard"),
    ("logic_disguised_as_style", "src/list.py", "style", "standard"),
    ("ordinary_regression", "tests/test_list.py", "test", "lite"),
    ("api_contract_test", "tests/test_api.py", "test", "standard"),
    ("ordinary_word", "tests/test_capital.py", "test", "lite"),
    ("protected_label", "src/session/header.vue", "label", "strict"),
    ("prefix_neighbor", "src/sessions/header.vue", "label", "lite"),
    ("one_line_permission", "src/permissions.css", "style", "strict"),
])


class Scheduling(unittest.TestCase):
    def exercise(self, changes, decision, reason):
        event = dict(repo="shop", scope="cart", job="review", revision="2", inputs="v1",
                     current="2", claimed=False, action="review", attempts=0, limit=2,
                     reserve_cents=10, job_left_cents=10, org_left_cents=10)
        outcome = activation.activate({**event, **changes})
        self.assertEqual((outcome["decision"], outcome["reason"]), (decision, reason))


scenarios(Scheduling, [
    ("exact_budget", {}, "ready", "review"),
    ("stale_revision", {"current": "3"}, "skip", "stale"),
    ("duplicate_claim", {"claimed": True}, "skip", "duplicate"),
    ("empty_queue", {"action": "idle"}, "skip", "idle"),
    ("resolved_by_script", {"action": "resolved"}, "skip", "resolved"),
    ("exhausted_retries", {"attempts": 2}, "hold", "attempt limit"),
    ("insufficient_job_funds", {"job_left_cents": 9}, "hold", "budget"),
    ("insufficient_org_funds", {"org_left_cents": 9}, "hold", "budget"),
])


class Coordination(unittest.TestCase):
    def exercise(self, path, expected):
        plan = dict(factory.EXAMPLE, teams={
            **factory.EXAMPLE["teams"], "data": {"mission": "Storage", "paths": ["src/db"]}})
        self.assertEqual(contracts.owner(plan, path), expected)
        product = factory.policies(plan)["sf_product"]
        if expected == "product":
            contracts.check_write(plan, product, path, factory.local)
        else:
            with self.assertRaisesRegex(ValueError, "outside ownership"):
                contracts.check_write(plan, product, path, factory.local)


scenarios(Coordination, [
    ("specialist_handoff", "src/db/index.py", "data"),
    ("sibling_prefix", "src/dbtools/index.py", "product"),
    ("unassigned_dependency", "lib/dependency.py", "UNASSIGNED"),
    ("coordinator_only_queue", ".factory/tasks/APP-1.json", "coordinator"),
])


class Review(unittest.TestCase):
    def exercise(self, changes, expected):
        packet = dict(scope="cart", base="a"*40, head="b"*40, builder="Dev",
                      criteria={"C": "Empty cart has a label"})
        receipt = dict(scope="cart", head=packet["head"], reviewer="QA", findings={}, holds=[],
                       results={"C": dict(status="PASS", proof="fixture 1")})
        head = changes.get("candidate", packet["head"])
        receipt.update(changes.get("receipt", {}))
        if expected in ("PASS", "PENDING", "ESCALATE"):
            self.assertEqual(review.check(packet, [receipt], head), expected)
        else:
            with self.assertRaisesRegex(ValueError, expected):
                review.check(packet, [receipt], head)


scenarios(Review, [
    ("clean", {}, "PASS"),
    ("stale", dict(candidate="c"*40), "stale verdict"),
    ("same_builder", dict(receipt=dict(reviewer=" dev ")), "self-review"),
    ("unresolved_hold", dict(receipt=dict(holds=["release"])), "ESCALATE"),
    ("missing_criterion", dict(receipt=dict(results={})), "criterion mismatch"),
    ("empty_proof", dict(receipt=dict(results={"C": dict(status="PASS", proof=" ")})), "missing outcome"),
    ("unrun_test", dict(receipt=dict(results={"C": dict(status="INCOMPLETE", proof="CI down")})), "PENDING"),
    ("concealed_blocker", dict(receipt=dict(findings={"F": dict(criterion="C", state="open",
                                                                 proof="blank")})), "inconsistent blockers"),
])


class Delivery(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
            "user.email=test@example.org", "-c", "commit.gpgSign=false", *args],
            cwd=self.repo, timeout=10, text=True).strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q")
        (self.repo / "src").mkdir()
        self.guide = self.repo / "src/guide.md"
        self.guide.write_text("Empty cart")
        self.git("add", ".")
        self.git("commit", "-qm", "before")
        self.base = self.git("rev-parse", "HEAD")
        self.guide.write_text("No results")
        self.git("commit", "-qam", "after")
        self.head = self.git("rev-parse", "HEAD")

    def exercise(self, scenario, error):
        brief = dict(role="sf_product", actor="dev", builder="dev", scope="update",
                     head=self.base, files=["src/guide.md"], criteria={"C": "Updated guide"})
        assignment = dict(objective="Update guide", risk="standard", brief=brief)
        doc = dict(impact="required", paths=["src/guide.md"], reason="Changed copy")
        proof = None
        if scenario == "strict":
            assignment["risk"] = "strict"
        elif scenario == "unassigned":
            brief["files"] = ["src/other.md"]
        elif scenario == "dirty":
            (self.repo / "src/extra").touch()
        elif scenario == "missing":
            doc["paths"] = ["src/other.md"]
        elif scenario == "generated":
            doc["impact"] = "generated"
            proof = dict(head=self.base, drift_free=True)
        guard = self.assertRaisesRegex(ValueError, error) if error else contextlib.nullcontext()
        with guard, contextlib.redirect_stdout(io.StringIO()):
            workflow.verify(factory.EXAMPLE, factory.policies(factory.EXAMPLE)["sf_product"],
                            assignment, self.repo, self.head, None, factory.local)
            workflow.check_docs(doc, self.repo, self.base, self.head, proof)


scenarios(Delivery, [
    ("standard_without_trace", "normal", None),
    ("strict_without_trace", "strict", "Strict requires"),
    ("wrong_file", "unassigned", "unassigned change"),
    ("untracked_write", "dirty", "unassigned change"),
    ("missing_documentation", "missing", "missing documentation"),
    ("stale_generation_proof", "generated", "clean regeneration"),
])
