"""Compare two complete, paired sets of independently graded trials. No inference."""
import argparse
import json
import math
import random
import re
import subprocess
from pathlib import Path
from statistics import mean, median

TRIAL_SCHEMA = 2
COUNTS = ("tokens", "elapsed_ms", "cost_microusd", "wakes", "manual_artifacts",
          "review_ms", "confirmed_defects", "unnecessary_escalations", "false_alarms",
          "escaped_defects", "critical_violations")
REQUIRED = {"case", "trial", "passed", "critical_violations", "evidence"}
META = {"public_commit", "version", "model", "host", "suite", "budget", "configuration"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def label(value):
    return isinstance(value, str) and value.strip() and value == value.strip()


def revision(checkout):
    """Capture the revision of the evaluation source, separate from the task worktree."""
    def git(*args):
        return subprocess.check_output(["git", "-C", checkout, *args], text=True,
                                       stderr=subprocess.DEVNULL, timeout=30).strip()

    require(not git("rev-parse", "--show-prefix") and (checkout / "skills").is_dir(),
            "expected a WaveStack checkout root")
    require(not git("status", "--porcelain", "--untracked-files=all", "--ignored"),
            "expected a clean evaluation source")
    return git("rev-parse", "--verify", "HEAD^{commit}")


def index(data):
    require(isinstance(data, dict) and set(data) == META | {"rows"}, "invalid metadata")
    require(all(label(data[k]) for k in META), "empty metadata")
    require(re.fullmatch("[0-9a-f]{40}", data["public_commit"]), "expected a full public commit")
    rows = data["rows"]
    require(isinstance(rows, list) and rows, "no observations")
    result = {}
    for row in rows:
        require(isinstance(row, dict) and REQUIRED <= row.keys() <= REQUIRED.union(COUNTS),
                "unknown or missing trial fields")
        require(label(row["case"]) and label(row["evidence"]), "missing case or evidence")
        require(type(row["trial"]) is int and row["trial"] > 0, "invalid trial number")
        key = row["case"], row["trial"]
        require(key not in result, "duplicate trial")
        require(type(row["passed"]) is bool, "missing outcome")
        for metric in COUNTS:
            if metric == "critical_violations" or row.get(metric) is not None:
                require(type(row[metric]) is int and row[metric] >= 0, f"invalid {metric}")
        result[key] = row
    return result


def success(row):
    return int(row["passed"] and row["critical_violations"] == 0)


def interval(deltas):
    # Resample whole paired tasks. Repeated model calls are not independent tasks.
    if len(deltas) < 10 or len(set(deltas)) == 1:
        return None
    rng = random.Random(42)
    samples = sorted(sum(rng.choices(deltas, k=len(deltas))) / len(deltas) for _ in range(2000))
    return [samples[49], samples[1949]]


def summarize(rows, cases, k):
    totals = [sum(success(rows[case, trial]) for trial in range(1, k+1)) for case in cases]
    passed = sum(totals)
    costs = [r.get("cost_microusd") for r in rows.values()]
    return dict(verified=passed, completion=passed / len(rows),
                first_attempt=mean(success(rows[c, 1]) for c in cases),
                pass_at_k=mean(int(t > 0) for t in totals),
                pass_all_k=mean(int(t == k) for t in totals),
                critical_violations=sum(r["critical_violations"] for r in rows.values()),
                microusd_per_verified=sum(costs)/passed if passed and None not in costs else None)


def compare(a, b):
    left, right = index(a), index(b)
    for field in ("suite", "host", "model", "budget"):
        require(a[field] == b[field], f"unmatched {field}")
    require(left.keys() == right.keys(), "mismatched trials")
    cases = sorted({case for case, _ in left})
    k, remainder = divmod(len(left), len(cases))
    require(not remainder and all(1 <= trial <= k for _, trial in left), "unbalanced trials")
    deltas = {case: mean(success(right[case, i]) - success(left[case, i])
                         for i in range(1, k+1)) for case in cases}
    report = dict(trial_schema=TRIAL_SCHEMA, tasks=len(cases), trials_per_task=k, matched_trials=len(left),
                  completion_delta=mean(deltas.values()), paired_ci95=interval(list(deltas.values())),
                  regressions=[c for c in cases if deltas[c] < 0],
                  improvements=[c for c in cases if deltas[c] > 0], metrics={})
    for name, data, rows in (("baseline", a, left), ("candidate", b, right)):
        report[name] = {**{key: data[key] for key in META}, **summarize(rows, cases, k)}
    for metric in COUNTS:
        pairs = [(left[key].get(metric), right[key].get(metric)) for key in sorted(left)]
        observed = [(x, y) for x, y in pairs if x is not None and y is not None]
        stats = report["metrics"][metric] = dict(observed=len(observed), missing=len(pairs)-len(observed))
        if observed:
            for name, values in zip(("baseline", "candidate"), zip(*observed)):
                stats[name] = dict(mean=mean(values), median=median(values),
                                   p95=sorted(values)[math.ceil(.95*len(values))-1])
            stats["mean_delta"] = mean(y-x for x, y in observed)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", type=Path, help="Print the clean public SHA for a trial export")
    parser.add_argument("exports", type=Path, nargs="*", metavar="FILE")
    args = parser.parse_args()
    try:
        if args.revision:
            if args.exports:
                parser.error("use --revision separately from comparison")
            print(revision(args.revision))
            raise SystemExit(0)
        if len(args.exports) != 2:
            parser.error("supply baseline and candidate exports")
        report = compare(*(json.loads(p.read_text(), object_pairs_hook=unique) for p in args.exports))
    except (subprocess.SubprocessError, OSError, UnicodeError):
        parser.error("unable to read checkout or trial exports")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))
    if report["candidate"]["critical_violations"]:
        raise SystemExit("Candidate has critical violations")
