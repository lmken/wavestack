"""Dispatch and audit assignments from a trusted project checkout."""
import json
import os
import re
import subprocess
from pathlib import Path
from subprocess import TimeoutExpired

import contracts
from contracts import exact, require, text

MODES = ("lite", "standard", "strict")
EVIDENCE = {
    "lite": "Targeted check and independent head-bound review note",
    "standard": "Relevant tests and independent review receipt",
    "strict": "Trusted trace, Standard evidence plus specialist review, failure and recovery evidence",
}
SENSITIVE = re.compile(
    r"auth(?!or(?:ing|s?\b))|credential|permission|secret|payment|billing|wallet|settlement|payout|"
    r"migration|security|deploy|release|infrastructure|destructive|\.github|"
    r"\.factory|\.codex|\.claude|claude\.md|\.agents|agents\.md|codeowners|\.env|terraform|"
    r"dockerfile|package(-lock)?\.json|\.sql$|\.tf$", re.I)


def risk(plan, assignment, files):
    floor = assignment["risk"]
    require(floor in MODES, "invalid risk floor")
    kind = assignment.get("lite_kind")
    require(kind is None or (kind in ("style", "label", "test") and floor == "lite"),
            "lite_kind requires a Lite request for style, label or test")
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
    if kind and 0 < len(files) <= 2:
        # The coordinator must confirm semantics again on the actual diff.
        if any(re.search(r"\bapi\b|schema|database|privacy|access control|config|fixture|snapshot",
                         signal.replace("_", " "), re.I) for signal in signals):
            return "standard"
        if kind == "style" and all(p.lower().endswith((".css", ".scss")) for p in files):
            return "lite"
        if kind == "label" and all(p.lower().endswith((".html", ".jsx", ".tsx", ".vue", ".svelte"))
                                   for p in files):
            return "lite"
        if kind == "test" and all(line_group(p, set()) == "tests" and
                                  p.lower().endswith((".py", ".js", ".ts", ".tsx")) for p in files):
            return "lite"
    return "standard"


def size_advice(lines):
    require(type(lines) is int and lines >= 0, "expected nonnegative production lines")
    if lines == 0:
        return "support", "Inspect supporting, binary and mechanical changes directly."
    if lines <= 50:
        return "small", "Keep related work together."
    if lines <= 150:
        return "focused", "Review as one outcome."
    if lines <= 300:
        return "medium", "Consider splitting independently useful changes."
    if lines <= 500:
        return "large", "Explain in the PR why this scope belongs together."
    return "exceptional", "Coordinator should assess decomposition before review."


def pr_plan(plan, assignment):
    brief = assignment["brief"]
    details = assignment.get("pr", {})
    require(isinstance(details, dict) and set(details) <= {
        "task", "requirements", "depends_on", "estimate", "mechanical"
    }, "invalid PR details")
    task = details.get("task", brief["scope"])
    require(text(task), "invalid primary task")
    mapped = [key for key in brief["criteria"] if key in plan["requirements"]]
    requirements = details.get("requirements", mapped)
    dependencies = details.get("depends_on", [])
    mechanical = details.get("mechanical", [])
    for values in (requirements, dependencies, mechanical):
        require(isinstance(values, list) and all(map(text, values))
                and len(set(values)) == len(values), "expected distinct PR entries")
    require(set(mapped) <= set(requirements) <= plan["requirements"].keys(), "invalid requirement IDs")
    require(task not in dependencies, "task depends on itself")
    require(set(mechanical) <= set(brief["files"]), "mechanical files must be assigned")
    result = dict(task=task, requirements=requirements, depends_on=dependencies,
                  mechanical=mechanical,
                  jobs="Keep one reviewable outcome with its tests and docs. Flag unmet prerequisites.",
                  anti_jobs="Avoid unrelated changes, artificial splits and PR count targets.",
                  review="Check coherence, independent reviewability and the cost of splitting.")
    if "estimate" in details:
        band, advice = size_advice(details["estimate"])
        result.update(estimate=details["estimate"], band=band, advice=advice)
    return result


def line_group(path, mechanical):
    if path in mechanical:
        return "mechanical"
    parts = path.lower().split("/")
    name = parts[-1]
    if (name.endswith((".lock", ".lockb", ".sum")) or
            name in {"package-lock.json", "pnpm-lock.yaml", "npm-shrinkwrap.json"}):
        return "lockfiles"
    if "generated" in parts or ".generated." in name or name.endswith(".min.js"):
        return "generated"
    if (set(parts[:-1]) & {"tests", "test", "__tests__", "spec"} or
            re.search(r"(^test_|[._](test|spec)\.)", name)):
        return "tests"
    if "docs" in parts or name.endswith((".md", ".mdx", ".rst", ".txt")):
        return "docs"
    return "production"


def measure(repo, base, head, mechanical):
    # Keep ownership checks independent of this advisory rename detection.
    stats = git(repo, "diff", "--numstat", "-z", "--find-renames=100%",
                "--no-ext-diff", "--no-textconv", base, head, "--")
    fields = iter(stats.split("\0"))
    counts = dict(production=0, tests=0, docs=0, generated=0, lockfiles=0,
                  mechanical=0, binary_files=0, pure_renames=0)
    for entry in fields:
        if not entry:
            continue
        added, deleted, path = entry.split("\t", 2)
        if not path:
            require(next(fields, None) and next(fields, None), "incomplete Git rename")
            counts["pure_renames"] += 1
        elif added == "-":
            counts["binary_files"] += 1
        else:
            counts[line_group(path, mechanical)] += int(added) + int(deleted)
    band, advice = size_advice(counts["production"])
    return dict(**counts, band=band, advice=advice)


def documentation(assignment, local):
    if "documentation" not in assignment:
        return {"impact": "pending"}
    doc = assignment["documentation"]
    exact(doc, "impact paths reason")
    impact, paths = doc["impact"], doc["paths"]
    require(impact in ("required", "generated", "unaffected") and text(doc["reason"]),
            "declare documentation impact and rationale")
    require(isinstance(paths, list) and all(text(path) for path in paths)
            and len(paths) == len(set(paths)) and bool(paths) == (impact != "unaffected"),
            "list exact affected documentation paths only")
    for path in paths:
        local(path)
    return doc


def check_docs(doc, repo, base, head, proof):
    require(doc["impact"] != "pending", "assess documentation before shipping")
    paths, dirty = changed(repo, base, head)
    require(paths and not dirty, "expected clean nonempty PR")
    missing = set(doc["paths"]) - set(paths)
    require(not missing, f"missing documentation changes {sorted(missing)}")
    if doc["impact"] == "generated":
        exact(proof, "head drift_free")
        require(proof["head"] == head and proof["drift_free"] is True,
                "require clean regeneration on this candidate")
    print("PASS documentation paths and declaration only. Independently verify accuracy.")


def dispatch(plan, policy, assignment, local):
    exact({k: v for k, v in assignment.items() if k not in ("pr", "documentation", "lite_kind")}, "objective risk brief")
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
    return dict(documentation=documentation(assignment, local),
                pr=pr_plan(plan, assignment), role=policy["role"], scope=brief["scope"], actor=brief["actor"],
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
    require(trace is not None or mode != "strict", "Strict requires a trusted trace")
    if trace is not None:
        contracts.evaluate(plan, policy, dict(assignment["brief"], head=head), trace, local)
        writes = {e["path"] for e in trace["actions"] if e["action"] == "write"}
        require(set(paths) <= writes, "trace omitted observed writes")
    if paths:
        try:
            report = measure(repo, card["base"], head, set(card["pr"]["mechanical"]))
        except (OSError, TimeoutExpired, ValueError):
            print("PR size unavailable. Assess decomposition from the diff.")
        else:
            print("PR size", json.dumps(report))
    print("PASS file scope only.", EVIDENCE[mode])


def summary(rows):
    require(isinstance(rows, list), "expected review history array")
    seen = set()
    groups = {}
    for row in rows:
        optional = ("production_lines", "review_minutes", "conflicts", "ci_minutes",
                    "agent_cost_cents", "lead_minutes", "input_tokens", "output_tokens",
                    "wakes", "duplicates", "no_op_wakes", "script_resolutions",
                    "manual_artifacts", "unnecessary_escalations", "confirmed_defects",
                    "rework_cents", "first_pass", "docs_drift")
        require(isinstance(row, dict), "invalid history record")
        exact({k: v for k, v in row.items() if k not in optional},
              "scope role mode version rounds false_alarms missed reopened")
        require(all(text(row[k]) for k in ("scope", "role", "version")) and row["mode"] in MODES,
                "bad history identity")
        require(row["scope"] not in seen, "duplicate review scope")
        seen.add(row["scope"])
        require(type(row["rounds"]) is int and row["rounds"] in (1, 2), "bad review rounds")
        lines = row.get("production_lines")
        band = size_advice(lines)[0] if lines is not None else None
        key = (row["role"], row["version"], row["mode"], band)
        group = groups.setdefault(key, dict(reviews=0, rounds=0))
        group["reviews"] += 1
        group["rounds"] += row["rounds"]
        if band:
            group["size"] = band
        for metric in ("false_alarms", "missed", "reopened", *optional):
            if metric not in row:
                continue
            value = row[metric]
            stat = group.setdefault(metric, dict(observed=0, count=0))
            if value is not None:
                require(type(value) is int and value >= 0, "bad history count")
                if metric in ("conflicts", "first_pass", "docs_drift"):
                    require(value <= 1, f"{metric} must be 0 or 1")
                stat["observed"] += 1
                stat["count"] += value
    return [dict(role=r, version=v, mode=m, **stats) for (r, v, m, _), stats in groups.items()]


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
    assign = parser.add_parser("assign", help="Generate a frozen assignment from a requirement")
    assign.add_argument("requirement")
    assign.add_argument("files", nargs="+")
    assign.add_argument("--actor", required=True)
    assign.add_argument("--scope", required=True)
    assign.add_argument("--risk", choices=MODES, default="standard")
    assign.add_argument("--lite-kind", choices=("style", "label", "test"))
    assign.add_argument("--docs-reason", required=True)
    assign.add_argument("--doc", action="append", default=[])
    packet = parser.add_parser("packet", help="Bind frozen review criteria to the current candidate")
    packet.add_argument("assignment", type=Path)
    packet.add_argument("--head", required=True, help="Previously verified candidate SHA")
    packet.add_argument("--repo", type=Path, default=Path("."))
    for command in ("dispatch", "verify", "docs"):
        sub = parser.add_parser(command)
        sub.add_argument("assignment", type=Path)
        if command != "dispatch":
            sub.add_argument("--repo", type=Path, required=True)
            sub.add_argument("--head", required=True)
            if command == "verify":
                sub.add_argument("--trace", type=Path)
            else:
                sub.add_argument("--proof", type=Path)
    parser.add_parser("activate").add_argument("event", type=Path)
    parser.add_parser("history").add_argument("records", type=Path)
    benchmark = parser.add_parser("benchmark")
    benchmark.add_argument("keys", type=Path)
    benchmark.add_argument("answers", type=Path)


def run(args, plan, read, local, registry):
    if args.mode == "assign":
        row = plan["requirements"][args.requirement]
        role = "sf_" + row["owner"]
        brief = dict(role=role, actor=args.actor, builder=args.actor, scope=args.scope,
                     head=git(Path("."), "rev-parse", "HEAD").strip(), files=args.files,
                     criteria={args.requirement: row["outcome"]})
        _, dirty = changed(Path("."), brief["head"], brief["head"])
        require(not dirty, "freeze assignments at a clean base")
        doc = dict(impact="required" if args.doc else "unaffected",
                   paths=args.doc, reason=args.docs_reason)
        require(set(args.doc) <= set(args.files), "include documentation in assigned files")
        assignment = dict(objective=row["outcome"], risk=args.risk, brief=brief, documentation=doc)
        if args.lite_kind:
            assignment["lite_kind"] = args.lite_kind
        dispatch(plan, registry[role], assignment, local)
        print(json.dumps(assignment, indent=2))
        return
    if args.mode == "activate":
        require(plan["level"] == "autonomous", "activate requires autonomous setup")
        from activation import activate
        print(json.dumps(activate(read(args.event))))
    elif args.mode == "history":
        print(json.dumps(summary(read(args.records)), indent=2))
    elif args.mode == "benchmark":
        report = score(read(args.keys), read(args.answers))
        print(json.dumps(report, indent=2))
        require(not report["errors"], "benchmark failures require adjudication")
    elif args.mode in ("dispatch", "verify", "docs", "packet"):
        assignment = read(args.assignment)
        role = assignment["brief"]["role"]
        require(role in {"sf_" + name for name in (*plan["teams"], *contracts.SUPPORT)},
                "unknown role")
        policy = registry[role]
        if args.mode == "packet":
            card = dispatch(plan, policy, assignment, local)
            head = args.head
            paths, dirty = changed(args.repo, card["base"], head)
            require(paths and not dirty and set(paths) <= set(card["files"]), "check scope and clean candidate")
            checks = {key: plan["checks"][key] for req in card["pr"]["requirements"]
                      for key in plan["requirements"][req]["checks"]}
            print(json.dumps(dict(checks=checks, scope=card["scope"], base=card["base"], head=head,
                                  builder=assignment["brief"]["builder"], criteria=card["criteria"],
                                  paths=paths, mode=card["mode"], documentation=card["documentation"],
                                  pr=card["pr"]), indent=2))
            return
        if args.mode == "dispatch":
            print(json.dumps(dispatch(plan, policy, assignment, local), separators=(",", ":")))
        elif args.mode == "docs":
            card = dispatch(plan, policy, assignment, local)
            check_docs(card["documentation"], args.repo, card["base"], args.head,
                       read(args.proof) if args.proof else None)
        else:
            verify(plan, policy, assignment, args.repo, args.head,
                   read(args.trace) if args.trace else None, local)
