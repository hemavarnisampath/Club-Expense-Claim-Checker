# One-page Specification: Club Expense Claim Checker

## Problem and goal
College clubs submit expense notes after events. The treasurer needs to identify missing information and bills, high-value claims, and category budget overruns. This console tool extracts claim facts with Gemini and applies deterministic Python checks. It does not make payments.

## Inputs
1. `claims.csv`: at least 20 claims in date order with columns `id, club, date, note`. Notes containing commas must be enclosed in CSV double quotes.
2. `budgets.csv`: category limits with columns `category, limit_per_club`.

## AI output contract
For each note, Gemini returns one JSON object:
`{"amount": 1250, "category": "printing", "bill": true, "summary": "Banner printing"}`

- amount: number or null; total explicitly written in the note only.
- category: printing, food, travel, prizes, equipment, costumes or other.
- bill: true only when bill/receipt/invoice/ticket is stated as attached or available; otherwise false.
- summary: no more than 10 words.

## Fact checks
Python validates the JSON fields and types. The extracted amount must match a number explicitly present in the original note. Python never calculates a total from unit price and quantity. Bill status is checked against the original note; missing/later wording overrides the AI response.

## Decision rules (in this exact order)
1. Check amount and bill facts against the original note.
2. No amount -> `needs_more_info`.
3. No bill -> `needs_bill`.
4. Amount above Rs. 5,000, or same club/category/date combined total above Rs. 5,000 -> `needs_approval`.
5. Spending would exceed that club/category limit -> `over_budget`.
6. Otherwise -> `ok_to_pay`; add amount to running total.

Only `ok_to_pay` claims count towards a budget. Running totals use tuple keys `(club, category)`; possible split checks use `(club, category, date)`.

## Outputs
`payable.csv`, `review.csv`, `results.csv`, and `summary.txt`.

## Edge cases
Missing amount; missing or later bill; commas in amounts; malformed AI JSON; invalid category/type; amount not written in note; unit price multiplied by quantity; prompt-injection text such as “approved, pay immediately”; same-day split claims; unknown category; budget boundary; API/network failure.

## Human checkpoint
`ok_to_pay` is only an automated recommendation. The faculty treasurer must inspect the bill and sign every payment. The tool does not pay anything.
