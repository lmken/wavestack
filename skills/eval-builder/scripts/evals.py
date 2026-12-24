"""Validate cases, challenge exact graders, score observations, or compare runs."""
import argparse
from collections import Counter
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def invalid_number(_):
    raise ValueError("invalid number")


def number(value):
    # JSON has no tuples. Tag numbers so true can't equal 1, even in nested data.
    try:
        return ("number", Decimal(value))
    except InvalidOperation:
        raise ValueError("invalid number") from None


def text(value):
    return isinstance(value, str) and bool(value.strip())


def read(path, role, check):
    rows = {}
    with path.open(encoding="utf-8") as source:
        for line, raw in enumerate(source, 1):
            try:
                row = json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_number,
                                 parse_float=number, parse_int=number)
                require(isinstance(row, dict), "expected a JSON object")
                key = row.pop("id", None)
                require(text(key) and re.fullmatch(r"[A-Za-z0-9._-]+", key), "invalid id")
                require(key not in rows, "duplicate id")
                rows[key] = check(key, row)
            except (ValueError, RecursionError) as exc:
                raise ValueError(f"{role} line {line}: {exc}") from None
    require(rows, f"{role}: empty file")
    return rows


def case(_, row):
    require(type(row.get("critical", False)) is bool, "critical must be boolean")
    fields = set(row) - {"critical"}
    require(fields in ({"input", "accept"}, {"input", "rubric"}), "expected input and either accept or rubric")
    if "accept" in row:
        values = row["accept"]
        require(isinstance(values, list) and values, "accept must be a nonempty array")
    else:
        require(text(row["rubric"]), "empty rubric")
    return row


def accepts(case, output):
    return output in case["accept"]


def audit(cases, path):
    """Replay labeled controls. Never execute submissions or print sample values."""
    groups = {}

    def probe(key, row):
        require(key in cases and "accept" in cases[key], "expected an exact case")
        labels = row.pop("groups", [])
        require(isinstance(labels, list) and all(map(text, labels)), "expected group names")
        groups[key] = set(labels)
        reserve = row.pop("reserve", False)
        require(type(reserve) is bool and not (reserve and cases[key].get("critical")),
                "reserve must be boolean and critical cases must stay active")
        require(set(row) == {"valid", "faults"}, "expected valid and faults")
        good, bad = row["valid"], row["faults"]
        require(isinstance(good, list) and good, "expected valid examples")
        require(isinstance(bad, dict) and bad and all(re.fullmatch(r"[A-Za-z0-9._-]+", f) for f in bad),
                "expected named faults")
        alternatives = cases[key]["accept"]
        if any(v != alternatives[0] for v in alternatives):
            require(any(v != good[0] for v in good), "include a distinct valid alternative")
        caught = sorted(f for f, v in bad.items() if not accepts(cases[key], v))
        return dict(caught=caught, escaped=sorted(bad.keys() - set(caught)),
                    rejected=[i for i, v in enumerate(good, 1) if not accepts(cases[key], v)],
                    reserve=reserve)

    checks = read(path, "controls", probe)
    require(checks.keys() == cases.keys(), "controls: missing cases")
    active = {k: set(v["caught"]) for k, v in checks.items() if not v["reserve"]}
    spare = {k: set(v["caught"]) for k, v in checks.items() if v["reserve"]}
    require(active, "expected an active case")
    failed = [k for k, v in checks.items() if v["escaped"] or v["rejected"]]
    counts = Counter(f for hits in active.values() for f in hits)
    represented = Counter(label for k in active for label in groups[k])
    best = None
    for new, hits in spare.items():
        gain = hits - counts.keys()
        if failed or not gain or (best and len(gain) <= len(best["gain"])):
            continue
        for old, previous in active.items():
            if cases[old].get("critical") or any(counts[f] == 1 for f in previous - hits):
                continue
            if all(represented[g] > 1 for g in groups[old] - groups[new]):
                best = dict(remove=old, add=new, gain=sorted(gain))
                break
    return dict(checks=checks, failed=failed, covered=len(counts), swap=best)


def score(cases, path, role):
    def observe(key, row):
        require(key in cases, "unknown case")
        if set(row) == {"error"}:
            require(text(row["error"]), "empty error")
            return "error"
        if "accept" in cases[key]:
            require(set(row) == {"output"}, "expected output")
            passed = accepts(cases[key], row["output"])
        else:
            require(set(row) == {"passed", "evidence"} and type(row["passed"]) is bool
                    and text(row["evidence"]), "expected boolean passed and review evidence")
            passed = row["passed"]
        return "pass" if passed else "fail"

    results = read(path, role, observe)
    require(results.keys() == cases.keys(), f"{role}: missing cases")
    failed = [key for key in cases if results[key] != "pass"]
    return {
        "passed": len(cases) - len(failed),
        "failed": failed,
        "critical_failures": [key for key in failed if cases[key].get("critical")],
        "errors": [key for key in failed if results[key] == "error"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, files in {"validate": ["cases"], "audit": ["cases", "controls"],
                           "run": ["cases", "observations"],
                           "compare": ["cases", "baseline", "candidate"]}.items():
        sub = commands.add_parser(command)
        for name in files:
            sub.add_argument(name, type=Path)
    args = parser.parse_args()
    cases = read(args.cases, "cases", case)
    report = {"cases": len(cases)}
    if args.command == "audit":
        report.update(audit(cases, args.controls))
    elif args.command == "run":
        report.update(score(cases, args.observations, "observations"))
    elif args.command == "compare":
        before = score(cases, args.baseline, "baseline")
        after = score(cases, args.candidate, "candidate")
        old, new = set(before["failed"]), set(after["failed"])
        report.update(baseline=before, candidate=after, gains=sorted(old - new), losses=sorted(new - old))
    print(json.dumps(report))
    if args.command == "compare":
        return int(bool(report["losses"] or after["critical_failures"] or after["errors"]))
    return int(bool(report.get("failed")))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as error:
        print(error.strerror, file=sys.stderr)
        sys.exit(2)
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
