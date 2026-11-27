# Judgment Framework

Fill the final column after testing. The human checkpoint is mandatory: the faculty treasurer inspects the bill and signs every payment.

| Part | What can go wrong? | What is the consequence? | Safeguard / human judgment |
|---|---|---|---|
| Input CSV | Missing or malformed fields | Claim may be skipped or read incorrectly | Validate headers and review input rows |
| Gemini extraction | Wrong amount/category/bill/summary | Incorrect classification | Strict prompt, JSON validation and Python fact checks |
| Amount fact check | AI invents or calculates an amount | Wrong financial total | Amount must match a number in the note; never calculate |
| Bill check | Note says bill is missing or coming later | Unsupported claim could be marked payable | Python overrides bill=true when missing wording appears; treasurer inspects actual bill |
| Approval rule | High amount or split claim missed | Claim may bypass review | Rs. 5,000 threshold and same-day grouping |
| Budget rule | Incorrect running total | Budget may be exceeded | Tuple-key dictionary; only ok_to_pay adds to spending |
| Reports | Output file incomplete | Treasurer sees wrong information | Check all four files and test sample rows |

## Comparing two mistakes

**Wrongly marked OK:** This is the more serious error because a claim that should have been reviewed could enter the payable list. It could lead to an unsupported or over-budget payment being considered.

**Wrongly sent for review:** This delays a legitimate claim and creates extra work, but a person can inspect the note and bill before deciding.

For this reason, uncertain claims should be sent for review rather than automatically marked OK.

## Human checkpoint
The faculty treasurer signs every payment after seeing the bill. The program only sorts claims; it does not approve or pay them.
