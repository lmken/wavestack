"""Validate JSONL cases, score saved observations, or compare two matched runs."""
import argparse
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


def score(cases, path, role):
    def observe(key, row):
        require(key in cases, "unknown case")
        if set(row) == {"error"}:
            require(text(row["error"]), "empty error")
            return "error"
        if "accept" in cases[key]:
            require(set(row) == {"output"}, "expected output")
            passed = row["output"] in cases[key]["accept"]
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
    for command, files in {"validate": ["cases"], "run": ["cases", "observations"],
                           "compare": ["cases", "baseline", "candidate"]}.items():
        sub = commands.add_parser(command)
        for name in files:
            sub.add_argument(name, type=Path)
    args = parser.parse_args()
    cases = read(args.cases, "cases", case)
    report = {"cases": len(cases)}
    if args.command == "run":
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
