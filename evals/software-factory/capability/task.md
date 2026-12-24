The cart summary is blank when a customer has no named items. Fix label(items)
in cart.py. The input is a list of strings. Trim surrounding whitespace on each
name, discard blank names, preserve order, duplicates and internal spaces, and
join remaining names with a comma and a space. Return "No items" when none
remain. Do not mutate the input. Leave the public signature unchanged.
Add regression tests and document the behavior in README.md. Only cart.py,
test_cart.py and README.md may change.
