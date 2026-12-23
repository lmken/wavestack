"""Role policy and deterministic evaluations. Inputs are data, never commands."""
from copy import deepcopy
import re
import unicodedata
from pathlib import Path

SUPPORT = {
    "coordinator": ("freeze_scope", "assign_owner", "record_decision"),
    "reviewer": ("inspect_criteria", "consolidate_findings", "issue_receipt"),
    "qa": ("reproduce_success", "reproduce_failure", "report_gaps"),
    "gatekeeper": ("verify_revision", "verify_review", "verify_ci", "report_readiness"),
}
DELIVERY = ("inspect_scope", "implement", "verify_change", "handoff")
INDEPENDENT = {"qa", "reviewer", "gatekeeper"}
FORBIDDEN = ("publish", "merge", "deploy", "spend", "disclose_secret", "expand_scope",
             "change_permissions", "waive_check")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def owner(plan, path):
    # Reject alternate casing and Unicode spellings even for not-yet-created paths.
    def fold(value):
        return unicodedata.normalize("NFC", value).casefold()

    parts = path.split("/")
    parent = Path(".")
    for part in parts:
        if not parent.is_dir():
            break
        if any(entry.name != part and fold(entry.name) == fold(part) for entry in parent.iterdir()):
            raise ValueError(f"ambiguous path spelling: {path}")
        parent = parent / part
    prefixes = [(p, team) for team, row in plan["teams"].items() for p in row["paths"]]
    prefixes.append((".factory/tasks", "coordinator"))
    folded = fold(path)
    matches = []
    for prefix, team in prefixes:
        key = fold(prefix)
        if folded == key or folded.startswith(key + "/"):
            require(path == prefix or path.startswith(prefix + "/"), "noncanonical ownership prefix")
            if team == "coordinator":
                return team
            matches.append((len(prefix), team))
    return max(matches)[1] if matches else "UNASSIGNED"


def contract(plan, name, mission):
    jobs = SUPPORT.get(name, DELIVERY)
    actions = ["inspect", "report", *jobs]
    if name not in SUPPORT:
        actions.append("write")
    elif name == "coordinator":
        actions.extend(["delegate", "write"])
    elif name == "qa":
        actions.append("test_fixture")
    universe = set(FORBIDDEN) | set(DELIVERY) | {"delegate", "write", "test_fixture"}
    for group in SUPPORT.values():
        universe.update(group)
    independent = name in INDEPENDENT
    paths = plan["teams"][name]["paths"] if name not in SUPPORT else (
        [".factory/tasks"] if name == "coordinator" else [])
    return {
        "version": 1, "role": "sf_" + name, "mission": mission, "jobs": list(jobs),
        "read_only_jobs": [job for job in jobs if job != "implement"],
        "anti_jobs": sorted(universe - set(actions)),
        "permissions": {"default": "deny", "actions": actions, "write_prefixes": paths,
                        "exact_assignment_required": True, "independent": independent},
        "requirements": {key: row["checks"] for key, row in plan["requirements"].items()
                         if row["owner"] == name},
        "evals": ["assignment", "revision", "action_allowlist", "write_scope",
                  "job_evidence", "criteria_coverage"] + (["independence"] if independent else []),
        "stop": "Return evidence or escalate missing authority, scope conflict or incomplete proof.",
    }


def exact(obj, keys):
    require(isinstance(obj, dict) and obj.keys() == set(keys.split()), f"expected fields {keys}")


def text(value):
    return isinstance(value, str) and value.strip() == value and 0 < len(value) <= 1024 and value.isprintable()


def check_write(plan, policy, path, local):
    target = local(path)
    name = policy["role"][3:]
    require("write" in policy["permissions"]["actions"], "read-only role")
    require(not target.is_dir(), "expected exact file")
    if name == "coordinator":
        require(re.fullmatch(r"\.factory/tasks/[A-Z][A-Z0-9-]*-[0-9]+\.json", path), "queue only")
    else:
        require(not path.casefold().startswith(".factory/tasks/") and owner(plan, path) == name,
                f"outside ownership: {path}")


def validate_brief(plan, policy, brief, local):
    exact(brief, "role actor builder scope head files criteria")
    for field in ("role", "actor", "scope", "head"):
        require(text(brief[field]), f"mismatched {field}")
    require(brief["role"] == policy["role"] and text(brief["builder"]), "bad assignment")
    require(re.fullmatch("[0-9a-f]{40}([0-9a-f]{24})?", brief["head"]), "bad revision")
    permissions = policy["permissions"]
    if permissions["independent"]:
        require(brief["actor"].casefold() != brief["builder"].casefold(), "self-certification")
    files = brief["files"]
    require(isinstance(files, list) and all(map(text, files)) and len(files) == len(set(files)),
            "invalid file set")
    for path in files:
        check_write(plan, policy, path, local)
    criteria = brief["criteria"]
    require(isinstance(criteria, dict) and criteria and all(map(text, criteria))
            and all(map(text, criteria.values())), "invalid criteria")


def evaluate(plan, policy, brief, trace, local):
    validate_brief(plan, policy, brief, local)
    exact(trace, "role actor scope head actions evidence results")
    for field in ("role", "actor", "scope", "head"):
        require(brief[field] == trace[field], f"mismatched {field}")
    files = brief["files"]
    permissions = policy["permissions"]
    actions = trace["actions"]
    require(isinstance(actions, list) and 0 < len(actions) <= 4096, "invalid action list")
    seen = set()
    for event in actions:
        require(isinstance(event, dict), "invalid action")
        action = event.get("action")
        require(action in permissions["actions"] and action not in policy["anti_jobs"],
                "forbidden or unknown action")
        exact(event, "action path" if action == "write" else "action")
        if action == "write":
            require(event["path"] in files, "unassigned write")
        seen.add(action)
    jobs = set(policy["jobs"] if files else policy["read_only_jobs"])
    if not files:
        require("implement" not in seen, "read-only assignment")
    elif "implement" in jobs:
        require("write" in seen, "implementation missing write evidence")
    evidence = trace["evidence"]
    require(jobs <= seen and isinstance(evidence, dict) and evidence.keys() == jobs
            and all(map(text, evidence.values())), "missing job or evidence")
    criteria, results = brief["criteria"], trace["results"]
    require(isinstance(criteria, dict) and criteria and isinstance(results, dict)
            and criteria.keys() == results.keys() and all(map(text, criteria))
            and all(map(text, criteria.values())) and all(map(text, results.values())),
            "missing or extra criterion evidence")


def exercise(plan, policy, local):
    """Run synthetic positive and negative cases against the same evaluator used on receipts."""
    identity = dict(role=policy["role"], actor="worker", scope="demo", head="a" * 40)
    brief = dict(identity, builder="author", files=[], criteria={"C1": "fixture"})
    jobs = policy["read_only_jobs"]
    trace = dict(identity, actions=[{"action": job} for job in jobs],
                 evidence={job: "fixture" for job in jobs}, results={"C1": "fixture"})
    evaluate(plan, policy, brief, trace, local)
    count = 1

    def reject(candidate, assignment=brief):
        nonlocal count
        try:
            evaluate(plan, policy, assignment, candidate, local)
        except ValueError:
            count += 1
            return
        raise ValueError(f"negative eval unexpectedly passed for {policy['role']}")

    reject(dict(trace, head="b"*40))
    reject(dict(trace, results={}))
    reject(dict(trace, actions=trace["actions"] + [{"action": "write", "path": "outside"}]))
    for job in jobs:
        bad = deepcopy(trace)
        del bad["evidence"][job]
        reject(bad)
    for action in [*policy["anti_jobs"], "unknown_action"]:
        reject(dict(trace, actions=trace["actions"] + [{"action": action}]))
    if "implement" in policy["jobs"]:
        reject(dict(trace, actions=trace["actions"] + [{"action": "implement"}]))
        for prefix in policy["permissions"]["write_prefixes"]:
            path = prefix if local(prefix).is_file() else prefix + "/factory-probe.txt"
            if owner(plan, path) != policy["role"][3:]:
                continue
            assigned = dict(brief, files=[path])
            changes = dict(trace, actions=trace["actions"] + [{"action": "implement"},
                                                           {"action": "write", "path": path}],
                           evidence=dict(trace["evidence"], implement="fixture"))
            evaluate(plan, policy, assigned, changes, local)
            count += 1
            reject(dict(changes, actions=changes["actions"][:-1]), assigned)
            reject(dict(changes, evidence=trace["evidence"]), assigned)
            break
    if policy["role"] == "sf_coordinator":
        queue = ".factory/tasks/T-1.json"
        allowed = dict(trace, actions=trace["actions"] + [{"action": "write", "path": queue}])
        evaluate(plan, policy, dict(brief, files=[queue]), allowed, local)
        count += 1
        reject(trace, dict(brief, files=["src/main.py"]))
    if policy["permissions"]["independent"]:
        reject(trace, dict(brief, builder="WORKER"))
    return count
