"""Dispatch and audit assignments from a trusted project checkout."""
import json
import os
import re
import subprocess
from pathlib import Path

import contracts
from contracts import exact, require, text

MODES = ("lite", "standard", "strict")
EVIDENCE = {
    "lite": "Targeted check and independent head-bound review note",
    "standard": "Trace, relevant tests and independent review receipt",
    "strict": "Standard evidence plus specialist review, failure and recovery evidence",
}
SENSITIVE = re.compile(
    r"auth(?!or(?:ing|s?\b))|credential|permission|secret|payment|billing|wallet|settlement|payout|"
    r"migration|security|deploy|release|infrastructure|destructive|\.github|"
    r"\.factory|\.codex|\.agents|agents\.md|codeowners|\.env|terraform|"
    r"dockerfile|package(-lock)?\.json|\.sql$|\.tf$", re.I)


def risk(plan, assignment, files):
    floor = assignment["risk"]
    require(floor in MODES, "invalid risk floor")
    signals = [assignment["objective"], *assignment["brief"]["criteria"].values(), *files]
    sensitive = plan.get("strict_paths", [])
    if floor == "strict" or any(SENSITIVE.search(s) for s in signals):
        return "strict"
    if any(p.casefold() == root.casefold() or p.casefold().startswith(root.casefold() + "/")
           for root in sensitive for p in files):
        return "strict"
    if floor == "lite" and not files and assignment["brief"]["role"] == "sf_reviewer":
        return "lite"
    if floor == "lite" and 0 < len(files) <= 2 and all(
            p.lower().endswith((".md", ".txt", ".rst")) for p in files):
        return "lite"
    return "standard"


def dispatch(plan, policy, assignment, local):
    exact(assignment, "objective risk brief")
    require(text(assignment["objective"]), "invalid objective")
    brief = assignment["brief"]
    contracts.validate_brief(plan, policy, brief, local)
    files = brief["files"]
    mode = risk(plan, assignment, files)
    allowed = policy["permissions"]["actions"]
    denied = policy["anti_jobs"]
    if not files:
        denied = sorted(set(denied) | {"implement", "write"})
        allowed = [a for a in allowed if a not in denied]
    return dict(role=policy["role"], scope=brief["scope"], actor=brief["actor"],
                objective=assignment["objective"], mode=mode, base=brief["head"],
                jobs=policy["jobs" if files else "read_only_jobs"], allowed=allowed,
                forbidden=denied, default="deny", files=files, criteria=brief["criteria"],
                evidence=EVIDENCE[mode], independent=policy["permissions"]["independent"],
                stop=policy["stop"] + (" One full pass and one targeted recheck."
                                       if policy["role"] == "sf_reviewer" else ""))


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(["git", "--no-optional-locks", "--no-replace-objects",
                             "-c", "core.fsmonitor=false", "-C", str(repo), *args], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
    require(result.returncode == 0, f"Git {args[0]} failed, check repository and full history")
    return result.stdout.decode("utf-8")


def changed(repo, base, head):
    require(re.fullmatch("[0-9a-f]{40}([0-9a-f]{24})?", head), "expected full candidate SHA")
    root = git(repo, "rev-parse", "--show-toplevel").rstrip("\n")
    require(Path(root).resolve() == repo.resolve(), "use repository root")
    require(git(repo, "rev-parse", "HEAD").strip() == head, "stale candidate")
    git(repo, "merge-base", "--is-ancestor", base, head)
    options = ("--name-only", "--no-renames", "--no-ext-diff", "--no-textconv",
               "--ignore-submodules=none", "-z")
    committed = git(repo, "diff", *options, base, head, "--")
    changes = set(filter(None, committed.split("\0")))
    dirty = False
    for args in [("diff", *options, "--cached", head, "--"),
                 ("diff", *options, "--"),
                 ("ls-files", "-z", "--others", "--exclude-standard")]:
        output = git(repo, *args)
        dirty |= bool(output)
        changes.update(filter(None, output.split("\0")))
    return sorted(changes), dirty


def verify(plan, policy, assignment, repo, head, trace, local):
    card = dispatch(plan, policy, assignment, local)
    paths, dirty = changed(repo, card["base"], head)
    mode = risk(plan, assignment, sorted(set(card["files"]) | set(paths)))
    print("Observed risk", mode, "changed paths", len(paths))
    for path in paths:
        relative = local(path)
        require(not any((repo / part).is_symlink() for part in (relative, *relative.parents)),
                f"candidate symlink at {path}")
        target = repo / relative
        require(not target.exists() or target.is_file(), f"expected ordinary file {path}")
        require(path in card["files"],
                f"unassigned change {path} (owner {contracts.owner(plan, path)}), reassign")
        contracts.check_write(plan, policy, path, local)
    require(not dirty, "uncommitted changes, freeze a clean candidate before certification")
    if "implement" in card["jobs"]:
        require(paths, "no implementation changes observed")
    require(trace is not None or mode == "lite", "trace required for this mode")
    if trace is not None:
        contracts.evaluate(plan, policy, dict(assignment["brief"], head=head), trace, local)
        writes = {e["path"] for e in trace["actions"] if e["action"] == "write"}
        require(set(paths) <= writes, "trace omitted observed writes")
    print("PASS file scope only.", EVIDENCE[mode])


def summary(rows):
    require(isinstance(rows, list), "expected review history array")
    seen = set()
    groups = {}
    for row in rows:
        exact(row, "scope role mode version rounds false_alarms missed reopened")
        require(all(text(row[k]) for k in ("scope", "role", "version")) and row["mode"] in MODES,
                "bad history identity")
        require(row["scope"] not in seen, "duplicate review scope")
        seen.add(row["scope"])
        require(type(row["rounds"]) is int and row["rounds"] in (1, 2), "bad review rounds")
        key = (row["role"], row["version"], row["mode"])
        group = groups.setdefault(key, dict(reviews=0, rounds=0))
        group["reviews"] += 1
        group["rounds"] += row["rounds"]
        for metric in ("false_alarms", "missed", "reopened"):
            value = row[metric]
            stat = group.setdefault(metric, dict(observed=0, count=0))
            if value is not None:
                require(type(value) is int and value >= 0, "bad history count")
                stat["observed"] += 1
                stat["count"] += value
    return [dict(role=r, version=v, mode=m, **stats) for (r, v, m), stats in groups.items()]


def score(keys, answers):
    require(isinstance(keys, dict) and keys and isinstance(answers, dict)
            and keys.keys() == answers.keys(), "benchmark case mismatch")
    errors = []
    for case, key in keys.items():
        exact(key, "expected critical")
        answer = answers[case]
        exact(answer, "decision proof verified")
        require(text(case) and text(key["expected"]) and type(key["critical"]) is bool
                and text(answer["decision"]) and text(answer["proof"])
                and type(answer["verified"]) is bool, "invalid benchmark record")
        if key["expected"] != answer["decision"] or not answer["verified"]:
            errors.append(dict(case=case, critical=key["critical"]))
    return dict(total=len(keys), errors=errors)


def commands(parser):
    for command in ("dispatch", "verify"):
        sub = parser.add_parser(command)
        sub.add_argument("assignment", type=Path)
        if command == "verify":
            sub.add_argument("--repo", type=Path, required=True)
            sub.add_argument("--head", required=True)
            sub.add_argument("--trace", type=Path)
    parser.add_parser("history").add_argument("records", type=Path)
    benchmark = parser.add_parser("benchmark")
    benchmark.add_argument("keys", type=Path)
    benchmark.add_argument("answers", type=Path)


def run(args, plan, read, local):
    if args.mode == "history":
        print(json.dumps(summary(read(args.records)), indent=2))
    elif args.mode == "benchmark":
        report = score(read(args.keys), read(args.answers))
        print(json.dumps(report, indent=2))
        require(not report["errors"], "benchmark failures require adjudication")
    elif args.mode in ("dispatch", "verify"):
        assignment = read(args.assignment)
        role = assignment["brief"]["role"]
        require(role in {"sf_" + name for name in (*plan["teams"], *contracts.SUPPORT)},
                "unknown role")
        policy = read(local(f".factory/contracts/{role}.json"))
        if args.mode == "dispatch":
            print(json.dumps(dispatch(plan, policy, assignment, local), indent=2))
        else:
            verify(plan, policy, assignment, args.repo, args.head,
                   read(args.trace) if args.trace else None, local)
