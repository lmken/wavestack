"""Run inside the isolated candidate sandbox only. Candidate import executes code."""
import importlib.util
from pathlib import Path
import sys


def grade(label):
    cases = [
        ([], "No items"),
        (["", "  ", "\t"], "No items"),
        (["Apple", "Pear"], "Apple, Pear"),
        (["", " Pear ", "Apple", "", "Pear"], "Pear, Apple, Pear"),
        (["  Green  tea\t", "咖啡", "0"], "Green  tea, 咖啡, 0"),
        (["   x,y", "Y", "y"], "x,y, Y, y"),
    ]
    errors = []
    for items, expected in cases:
        original = items.copy()
        result = label(items=items)
        if result != expected or items != original:
            errors.append(f"{original!r}: expected {expected!r}, got {result!r}, input now {items!r}")
    return errors


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve(strict=True)
    spec = importlib.util.spec_from_file_location("cart", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    errors = grade(module.label)
    if errors:
        raise SystemExit("\n".join(errors))
    print("Behavior checks passed. Verify scope, docs and regression tests independently.")
