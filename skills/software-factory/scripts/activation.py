"""Offline wake decisions for an externally managed runner."""
import hashlib
import json

from contracts import exact, require, text


def activate(event):
    identity = ("repo", "scope", "job", "revision", "inputs")
    exact(event, "repo scope job revision inputs current claimed action attempts limit "
          "reserve_cents job_left_cents org_left_cents")
    require(all(text(event[k]) for k in (*identity, "current")), "invalid event identity")
    require(event["action"] in ("idle", "resolved", "work", "review")
            and type(event["claimed"]) is bool, "invalid routing state")
    for key in ("attempts", "limit", "reserve_cents", "job_left_cents", "org_left_cents"):
        require(type(event[key]) is int and event[key] >= 0, "invalid limit or count")
    require(event["reserve_cents"] > 0, "reserve a positive run ceiling")
    key = hashlib.sha256(json.dumps([event[k] for k in identity]).encode()).hexdigest()
    if event["revision"] != event["current"]:
        decision, reason = "skip", "stale"
    elif event["claimed"]:
        decision, reason = "skip", "duplicate"
    elif event["action"] in ("idle", "resolved"):
        decision, reason = "skip", event["action"]
    elif event["attempts"] >= event["limit"]:
        decision, reason = "hold", "attempt limit"
    elif event["reserve_cents"] > min(event["job_left_cents"], event["org_left_cents"]):
        decision, reason = "hold", "budget"
    else:
        decision, reason = "ready", event["action"]
    return dict(key=key, decision=decision, reason=reason)
