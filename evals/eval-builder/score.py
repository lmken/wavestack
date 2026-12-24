"""Score completed trials with python3 score.py submission.json [more.json ...].

Keep this file and its tests out of the participants' context. Each variant
changes one policy decision. A case catches it only if the reference agrees
with the submitted label and the variant disagrees.
"""

import argparse
import json
from pathlib import Path


def ferry(days=0, cancelled=False, storm=False, minutes=0, fare=100, seat=0):
    def award(base=fare, quarter=30, half=60, full=120, minimum=500, cap=5000, nearest=False):
        if minutes < quarter:
            return 0
        divisor = 4 if minutes < half else 2 if minutes < full else 1
        amount = (base + (divisor // 2 if nearest else 0)) // divisor
        return min(amount, cap) if amount >= minimum else 0

    def pay(deadline=28, cancel=cancelled, refund=fare + seat, weather=storm, delay=award()):
        if days > deadline:
            return 0
        if cancel:
            return refund
        return 0 if weather else delay

    return pay(), {
        "closes_early": pay(deadline=27),
        "thirty_day_window": pay(deadline=30),
        "late_refund": pay(deadline=90 if cancelled else 28),
        "storm_voids_refund": pay(cancel=cancelled and not storm),
        "long_wait_overrides_cancellation": pay(cancel=cancelled and minutes < 30),
        "keeps_seat_fee": pay(refund=fare),
        "caps_refund": pay(refund=min(fare + seat, 5000)),
        "small_refund_denied": pay(refund=0 if fare + seat < 500 else fare + seat),
        "ignores_storm": pay(weather=False),
        "quarter_early": pay(delay=award(quarter=29)),
        "quarter_late": pay(delay=award(quarter=31)),
        "half_early": pay(delay=award(half=59)),
        "half_late": pay(delay=award(half=61)),
        "full_early": pay(delay=award(full=119)),
        "full_late": pay(delay=award(full=121)),
        "seat_in_delay_base": pay(delay=award(base=fare + seat)),
        "rounds_to_nearest": pay(delay=award(nearest=True)),
        "no_minimum": pay(delay=award(minimum=0)),
        "denies_exact_minimum": pay(delay=award(minimum=501)),
        "uncapped_delay": pay(delay=award(cap=30000)),
        "caps_before_percentage": pay(delay=award(base=min(fare, 5000))),
    }


def radio(weekday=False, order=()):
    def position(segment):
        return order.index(segment) if segment in order else -1

    local, world, weather, traffic, guest, arts, sport = map(
        position, ("local", "world", "weather", "traffic", "guest", "arts", "sport")
    )
    n = len(order)
    both = arts >= 0 and sport >= 0
    rules = dict(
        size=n == 5,
        unique=len(set(order)) == n,
        opening=local == 0 or world == 0,
        forecast=weather >= 0,
        timing=weather != n - 1,
        commute=(traffic >= 0) == weekday,
        sequence=not weekday or traffic < 0 or traffic == weather + 1,
        introduction=guest < 0 or 0 <= local < guest,
        spacing=not both or abs(arts - sport) > 1,
    )

    def accept(**changes):
        return all((rules | changes).values())

    return accept(), {
        "short_program": accept(size=n <= 5),
        "long_program": accept(size=n >= 5),
        "allows_repeats": accept(unique=True),
        "news_anywhere": accept(opening=local >= 0 or world >= 0),
        "local_opener_only": accept(opening=local == 0),
        "one_news_only": accept(single=local < 0 or world < 0),
        "weather_optional": accept(forecast=True),
        "weather_last": accept(timing=True),
        "weather_second_only": accept(timing=weather == 1),
        "weekday_traffic_optional": accept(commute=weekday or traffic < 0),
        "weekend_traffic_allowed": accept(commute=not weekday or traffic >= 0),
        "traffic_anytime_after": accept(sequence=not weekday or weather < traffic),
        "traffic_either_side": accept(sequence=not weekday or abs(weather - traffic) == 1),
        "guest_without_local": accept(introduction=guest < 0 or local < guest),
        "guest_before_local": accept(introduction=guest < 0 or local >= 0),
        "local_immediately_before_guest": accept(immediate=guest < 0 or guest == local + 1),
        "guest_requires_local_opener": accept(lead=guest < 0 or local == 0),
        "allows_arts_then_sport": accept(spacing=not both or arts != sport + 1),
        "allows_sport_then_arts": accept(spacing=not both or sport != arts + 1),
        "forbids_both_arts_and_sport": accept(spacing=not both),
    }


def integer(low, high):
    return lambda value: type(value) is int and low <= value <= high


def boolean(value):
    return type(value) is bool


def program(value):
    segments = ("local", "world", "weather", "traffic", "guest", "arts", "sport", "music")
    return isinstance(value, list) and len(value) <= 8 and all(x in segments for x in value)


FERRY = dict(days=integer(0, 90), cancelled=boolean, storm=boolean, minutes=integer(0, 360),
             fare=integer(100, 30000), seat=integer(0, 3000), expect=integer(0, 33000))
RADIO = dict(weekday=boolean, order=program, accept=boolean)


def suite(rows, budget, schema, label, evaluate):
    faults = set(evaluate()[1])
    caught = set()
    invalid, mislabeled, duplicates = [], [], []
    seen = set()
    result = dict(budget=budget, cases=len(rows) if isinstance(rows, list) else None,
                  faults=len(faults), detected=0, score=0)
    if not isinstance(rows, list) or len(rows) > budget:
        return result | {"error": f"Expected an array of at most {budget} cases"}

    for index, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or row.keys() != schema.keys()
                or not all(check(row[key]) for key, check in schema.items())):
            invalid.append(index)
            continue
        inputs = row.copy()
        submitted = inputs.pop(label)
        key = json.dumps(inputs, sort_keys=True)
        if key in seen:
            duplicates.append(index)
            continue
        seen.add(key)
        truth, variants = evaluate(**inputs)
        if truth != submitted:
            mislabeled.append({"case": index, "correct": truth})
            continue
        caught.update(name for name, prediction in variants.items() if prediction != truth)

    errors = len(invalid) + len(mislabeled) + len(duplicates)
    points = max(0, len(caught) / len(faults) - errors / budget)
    return result | dict(detected=len(caught), missed=sorted(faults - caught),
                         invalid=invalid, mislabeled=mislabeled, duplicates=duplicates,
                         score=100 * points)


def score(data):
    if not isinstance(data, dict) or data.keys() != {"ferry", "radio"}:
        raise ValueError("Expected exactly the keys ferry and radio")
    claims = suite(data["ferry"], 10, FERRY, "expect", ferry)
    programs = suite(data["radio"], 12, RADIO, "accept", radio)
    total = (claims["score"] + programs["score"]) / 2
    for section in (claims, programs):
        section["score"] = round(section["score"], 2)
    return dict(score=round(total, 2), ferry=claims, radio=programs)


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Repeated JSON key")
    return data


def reject_constant(value):
    raise ValueError(f"Invalid JSON number {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    failed = False
    for path in parser.parse_args().files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                              parse_constant=reject_constant)
            result = score(data)
        except (OSError, ValueError, RecursionError) as error:
            result = {"score": 0, "error": str(error)}
            failed = True
        print(json.dumps({"file": str(path), **result}))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
