"""Portable, offline Software Factory installer and registry checks. Python 3.10+."""
import argparse
import json
import re
import sys
from subprocess import TimeoutExpired
from pathlib import Path

sys.dont_write_bytecode = True
import contracts
import workflow

SOURCE = Path(__file__).resolve().parents[1]
KIT = ".agents/skills/software-factory"
PLAN = ".factory/project.json"
FILES = ("scripts/workflow.py", "references/delivery.md", "references/learning.md",
         "SKILL.md", "agents/openai.yaml", "references/operations.md",
         "references/contracts.md", "scripts/contracts.py",
         "references/review.md", "scripts/factory.py", "scripts/review.py", "scripts/test_factory.py")
LINK = "## Software Factory\n\nFor coordinated delivery and independent PR reviews follow " \
       f"[Software Factory]({KIT}/SKILL.md) and the [project registry]({PLAN}).\n"
ROLES = {
    "coordinator": "Route claims, freeze briefs, reconcile dependencies and decisions. Do not implement.",
    "reviewer": "Independently review only the frozen criteria. No edits. Return one consolidated receipt.",
    "qa": "Independently reproduce assigned success and failure cases. Report evidence and missing checks.",
    "gatekeeper": "Check the exact candidate, independent receipts, CI and release authority. Report only.",
}
EXAMPLE = {
    "version": 1,
    "teams": {"product": {"mission": "Build the user journey", "paths": ["src", "tests"]}},
    "checks": {"journey": "Exercise empty and populated results in an isolated fixture"},
    "requirements": {"APP-1": {"owner": "product", "outcome": "Empty results are clearly identified",
                               "checks": ["journey"], "tests": []}},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def valid_text(value):
    return isinstance(value, str) and value.strip() and value.isprintable()


def local(name):
    require(valid_text(name) and not name.startswith("/") and "\\" not in name
            and ":" not in name and not set(name.split("/")) & {"", ".", "..", ".git"},
            f"invalid portable path {name!r}")
    path = Path(name)
    require(not any(p.is_symlink() for p in (path, *path.parents)), f"symlink at {name}")
    return path


def validate(plan):
    require(type(plan) is dict and set(plan) - {"strict_paths"} == set(EXAMPLE) and type(plan["version"]) is int
            and plan["version"] == 1, "expected version 1 project")
    teams, checks, requirements = (plan[k] for k in ("teams", "checks", "requirements"))
    for group in (teams, checks, requirements):
        require(isinstance(group, dict) and group, "empty or invalid registry")
    require(isinstance(plan.get("strict_paths", []), list), "invalid strict paths")
    for prefix in plan.get("strict_paths", []):
        local(prefix)
    paths = set()
    for name, team in teams.items():
        require(re.fullmatch("[a-z][a-z0-9_-]{0,39}", name) and name not in ROLES,
                f"invalid team {name}")
        require(isinstance(team, dict) and set(team) == {"mission", "paths"}
                and valid_text(team["mission"]) and isinstance(team["paths"], list), name)
        for prefix in team["paths"]:
            local(prefix)
            require(prefix.casefold() not in paths, f"ambiguous ownership {prefix}")
            paths.add(prefix.casefold())
    for key, action in checks.items():
        require(valid_text(key) and valid_text(action), "invalid check")
    for key, row in requirements.items():
        require(re.fullmatch("[A-Z][A-Z0-9-]*-[0-9]+", key) and isinstance(row, dict)
                and set(row) == {"owner", "outcome", "checks", "tests"}
                and row["owner"] in teams and valid_text(row["outcome"])
                and isinstance(row["checks"], list) and row["checks"]
                and all(c in checks for c in row["checks"]) and isinstance(row["tests"], list),
                f"invalid requirement {key}")
        for path in row["tests"]:
            require(local(path).is_file(), f"{key} missing test {path}")


def outputs(plan):
    files = {f"{KIT}/{name}": (SOURCE / name).read_bytes() for name in FILES}
    files[PLAN] = (json.dumps(plan, indent=2, ensure_ascii=False) + "\n").encode()
    roles = dict(ROLES)
    for name, team in plan["teams"].items():
        roles[name] = team["mission"]
    for name, mission in roles.items():
        target = f".factory/contracts/sf_{name}.json"
        policy = contracts.contract(plan, name, mission)
        files[target] = (json.dumps(policy, indent=2, ensure_ascii=False) + "\n").encode()
        prompt = (f"Use the coordinator's dispatch card and {target}. {mission} "
                  "Respect repository policy. Stop on conflict or missing scope. "
                  f"For missing details consult {KIT}/references/delivery.md. "
                  "Report evidence and limitations.")
        values = {"name": f"sf_{name}", "description": mission, "developer_instructions": prompt}
        files[f".codex/agents/sf_{name}.toml"] = "".join(
            f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in values.items()).encode()
    return files


def install(plan, mode, apply=False):
    pending = {}
    wanted = outputs(plan)
    for existing in local(".factory/contracts").glob("*.json"):
        require(existing.as_posix() in wanted, f"unmapped contract {existing}")
    for existing in local(".codex/agents").glob("sf_*.toml"):
        require(existing.as_posix() in wanted, f"unmapped role {existing}, reconcile manually")
    for name, data in wanted.items():
        path = local(name)
        if path.exists():
            require(path.is_file(), f"not file {name}")
            if name != PLAN or mode == "setup":
                require(path.read_bytes() == data or (name == PLAN and read(path) == plan),
                        f"conflict or drift in {name}, reconcile manually")
        else:
            pending[path] = data
        for parent in path.parents:
            require(not parent.exists() or parent.is_dir(), f"invalid directory {parent}")
    agents = local("AGENTS.md")
    old = agents.read_bytes() if agents.exists() else b""
    if LINK.encode() not in old:
        require(b"## Software Factory" not in old, "conflicting AGENTS.md section")
        pending[agents] = (b"\n\n" if old else b"") + LINK.encode()
    if mode != "setup":
        require(not pending, f"missing installation entries {list(map(str, pending))}")
        return
    for path, data in pending.items():
        print("write" if apply else "plan", path)
        if apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("ab" if path == agents and old else "xb") as dest:
                dest.write(data)
    if not pending:
        print("up to date")


def tasks(plan, show):
    for path in sorted(local(".factory/tasks").glob("*.json")):
        task = read(local(path.as_posix()))
        state = task["state"]
        require(task["id"] == path.stem and re.fullmatch("[A-Z][A-Z0-9-]*-[0-9]+", path.stem)
                and task["owner"] in plan["teams"] and valid_text(task["brief"])
                and isinstance(task["requirements"], list) and task["requirements"]
                and all(key in plan["requirements"] for key in task["requirements"])
                and state in ("ready", "active", "review", "blocked", "verified", "released")
                and isinstance(task["evidence"], list) and all(map(valid_text, task["evidence"]))
                and (state not in ("review", "verified", "released") or task["evidence"])
                and (state != "blocked" or valid_text(task.get("reason"))), f"invalid task {path}")
        if show:
            print(state, path.stem, task["owner"], task["brief"], task.get("reason", ""))
            for field in ("candidate", "next", "claim", "evidence"):
                if task.get(field):
                    print(" ", field, json.dumps(task[field], ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for name in ("example", "check", "status"):
        commands.add_parser(name)
    workflow.commands(commands)
    evaluation = commands.add_parser("eval")
    evaluation.add_argument("--brief", type=Path)
    evaluation.add_argument("--trace", type=Path)
    setup = commands.add_parser("setup")
    setup.add_argument("plan", type=Path)
    setup.add_argument("--apply", action="store_true")
    commands.add_parser("route").add_argument("paths", nargs="+")
    args = parser.parse_args()
    if args.mode == "example":
        print(json.dumps(EXAMPLE, indent=2))
        return
    plan = read(args.plan if args.mode == "setup" else local(PLAN))
    validate(plan)
    tasks(plan, args.mode == "status")
    install(plan, args.mode, getattr(args, "apply", False))
    workflow.run(args, plan, read, local)
    if args.mode == "eval":
        require(bool(args.brief) == bool(args.trace), "supply both --brief and --trace or neither")
        policies = {p.stem: read(local(p.as_posix()))
                    for p in sorted(local(".factory/contracts").glob("sf_*.json"))}
        if args.brief:
            brief = read(args.brief)
            contracts.evaluate(plan, policies[brief["role"]], brief, read(args.trace), local)
            print("PASS recorded behavior", brief["role"], brief["scope"])
        else:
            for name, policy in policies.items():
                count = contracts.exercise(plan, policy, local)
                print("PASS", name, count, "synthetic cases")
    if args.mode == "route":
        missing = []
        for name in args.paths:
            local(name)
            owner = contracts.owner(plan, name)
            print(name, owner)
            if owner == "UNASSIGNED":
                missing.append(name)
        require(not missing, f"assign paths before editing {missing}")
    if args.mode in ("check", "status"):
        print(len(plan["teams"]), "teams,", len(plan["requirements"]), "requirements")
        if args.mode == "status":
            for key, row in plan["requirements"].items():
                print(key, row["owner"], row["outcome"], "checks", *row["checks"])


if __name__ == "__main__":
    try:
        main()
    except (TimeoutExpired, OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"factory: {error}")
