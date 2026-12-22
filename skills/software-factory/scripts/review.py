"""Validate a private review ledger against a separately frozen packet and current head."""
import argparse
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from factory import read, require, valid_text


def revision(value):
    require(isinstance(value, str) and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value),
            "expected full revision or manifest digest")


def check(packet, rounds, head):
    revision(packet["base"])
    revision(packet["head"])
    revision(head)
    criteria = packet["criteria"]
    require(valid_text(packet["scope"]) and valid_text(packet["builder"]) and isinstance(criteria, dict)
            and criteria and all(valid_text(k) and valid_text(v) for k, v in criteria.items()),
            "invalid packet")
    require(1 <= len(rounds) <= 2, "review budget exhausted")
    previous = None
    unresolved = set()
    for row in rounds:
        revision(row["head"])
        require(row["scope"] == packet["scope"] and valid_text(row["reviewer"])
                and row["reviewer"].strip().casefold() != packet["builder"].strip().casefold(),
                "scope mismatch or self-review")
        if previous is None:
            require(row["head"] == packet["head"], "wrong first head")
        else:
            require(row["previous"] == previous["head"] and valid_text(row["delta"]),
                    "missing delta evidence")
        results = row["results"]
        require(isinstance(results, dict) and results.keys() == criteria.keys(), "criterion mismatch")
        for result in results.values():
            require(result["status"] in ("PASS", "CHANGES", "INCOMPLETE")
                    and valid_text(result["proof"]), "missing outcome or evidence")
        findings = row["findings"]
        require(isinstance(findings, dict) and unresolved <= findings.keys(), "dropped finding")
        unresolved = set()
        for key, item in findings.items():
            require(valid_text(key) and item["criterion"] in criteria and valid_text(item["proof"])
                    and item["state"] in ("open", "fixed", "dismissed"), "invalid finding")
            if previous:
                if key in previous["findings"]:
                    require(previous["findings"][key]["criterion"] == item["criterion"], "reassigned ID")
                else:
                    require(valid_text(item.get("regression")) and previous["head"] != row["head"],
                            "new finding needs delta regression evidence")
            if item["state"] == "open":
                unresolved.add(key)
        require({findings[k]["criterion"] for k in unresolved} ==
                {k for k, v in results.items() if v["status"] == "CHANGES"}, "inconsistent blockers")
        require(isinstance(row["holds"], list) and all(map(valid_text, row["holds"])), "invalid holds")
        if previous and any(h not in row["holds"] for h in previous["holds"]):
            require(valid_text(row.get("hold_resolution")), "missing safety hold resolution")
        previous = row
    require(previous["head"] == head, "stale verdict")
    if previous["holds"] or any(v["status"] != "PASS" for v in previous["results"].values()):
        return "ESCALATE" if len(rounds) == 2 or previous["holds"] else "PENDING"
    return "PASS"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("head")
    parser.add_argument("receipts", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        verdict = check(read(args.packet), [read(p) for p in args.receipts], args.head)
        print(verdict)
        sys.exit(0 if verdict == "PASS" else 1)
    except (OSError, KeyError, ValueError, TypeError) as error:
        sys.exit(f"invalid review: {error}")
