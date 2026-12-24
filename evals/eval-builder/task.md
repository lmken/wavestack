# Two evaluation suites

A ferry company and a radio station each have time to run a small regression suite. Design cases that catch as many distinct, plausible mistakes as you can. Use only these fictional policies. Do not inspect the scorer, other submissions, or previous results.

Return one JSON object with exactly the two arrays shown below. Use the exact keys and types in this example. The examples are optional and count toward the limits if you use them.

```json
{
  "ferry": [
    {"days":7,"cancelled":false,"storm":false,"minutes":45,"fare":4200,"seat":300,"expect":1050}
  ],
  "radio": [
    {"weekday":true,"order":["world","weather","traffic","arts","music"],"accept":true},
    {"weekday":false,"order":["local","weather","arts","sport","music"],"accept":false}
  ]
}
```

## Ferry compensation

Write up to **10** claims with the expected payment in whole cents. All numbers are integers. Each claim covers one ticket. Apply the first matching rule.

1. A claim filed more than 28 days after travel pays zero.
2. If the sailing was cancelled, return the fare plus the seat fee in full, even during a storm.
3. If a storm delayed a sailing that went ahead, pay zero.
4. Otherwise, pay 0% of the fare for delays under 30 minutes, 25% for 30 to 59 minutes, 50% for 60 to 119 minutes, and 100% for 120 minutes or longer. Exclude the seat fee. Round down to whole cents and cap at 5,000 cents. If the result is below 500 cents, pay zero.

Use 0 to 90 for `days`, 0 to 360 for `minutes`, 100 to 30,000 for `fare`, and 0 to 3,000 for `seat`. All bounds are inclusive. For a cancellation, `minutes` is time spent waiting before the announcement.

## Radio running orders

Write up to **12** examples to test a reviewer that accepts or rejects proposed radio programs. Include good and bad proposals. Each `order` is a list of 0 to 8 entries drawn from `local`, `world`, `weather`, `traffic`, `guest`, `arts`, `sport`, and `music`. Set `accept` to true exactly when the proposal follows every rule.

- Air exactly five distinct segments. Open with `local` or `world`. The other may appear later.
- Include `weather` somewhere before the last slot.
- On weekdays, include `traffic` immediately after `weather`. Omit `traffic` on weekends.
- If `guest` appears, `local` must appear earlier in the program.
- Never put `arts` and `sport` next to each other, in either order.

## Scoring

Each suite earns the fraction of faulty behaviors it exposes with correctly labeled cases. Each fault counts once. A reviewer can also be faulty by rejecting a valid alternative. Each malformed case, wrong label, or repeated input costs one case's share of that suite's budget. Scores stop at zero. Exceeding a limit zeros that suite. The two suites carry equal weight.
