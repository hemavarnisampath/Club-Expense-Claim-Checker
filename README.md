# Club Expense Claim Checker

A console-based Python project that checks club expense claims using offline, rule-based extraction and validation.

The program reads expense notes, extracts amounts and categories using regular expressions and keywords, checks bill availability, applies validation rules and club budgets, and generates four reports.

## Important Safety Boundary

This tool does not approve or pay claims. `ok_to_pay` means only that the automated checks passed. The faculty treasurer must inspect the original bill and sign every payment.

## Requirements

- Windows 10/11
- Python 3.10 or newer
- VS Code

**Note:** The current version works offline. It does not require a Gemini API key or internet connection.

## Project Files

- `claims.csv`: Example expense claims.
- `budgets.csv`: Category budget limits.
- `main.py`: Reads input files and coordinates the project.
- `ai_helper.py`: Performs offline rule-based extraction using regular expressions and keywords.
- `claim_checker.py`: Validates extracted information and applies decision rules.
- `reports.py`: Generates the four output reports.
- `test_project.py`: Contains unit tests.
- `eval_harness.py`: Runs five fixed evaluation cases.
- `system_prompt.txt`: Original project prompt documentation.
- `specification.md`: Project specification.
- `requirements.txt`: Python package requirements.

## Setup on Windows PowerShell

1. Open the project folder in VS Code.
2. Open Terminal → New Terminal.
3. Activate the existing virtual environment if it is not already active:

   `..\.venv\Scripts\Activate.ps1`

   If your virtual environment is located inside the project folder instead, use:

   `.\.venv\Scripts\Activate.ps1`

4. If required packages are listed in `requirements.txt`, install them:

   `python -m pip install -r requirements.txt`

## Run the Tests

Run the unit tests:

`python -m unittest -v test_project.py`

Run the evaluation harness:

`python eval_harness.py`

The expected evaluation result is 5/5 passed.

## Run the Complete Project

Run:

`python main.py`

The program processes the claims from `claims.csv` and generates:

- `payable.csv`
- `review.csv`
- `results.csv`
- `summary.txt`

## Important CSV Rule

Keep the CSV header as `id,club,date,note`.

If a note contains a comma, put the entire note in double quotes. Use dates in `YYYY-MM-DD` format.

## Limitations

- Rule-based extraction depends on the wording of the expense note.
- Ambiguous claims should be reviewed rather than guessed.
- A text note saying that a bill is attached does not prove that the original bill was inspected.
- Possible split claims may require additional approval.
- Human treasurer approval remains mandatory.

## Testing Results

The current project verification results:

- Main program: Successfully processed 20 claims.
- Unit tests: 21/21 passed.
- Evaluation harness: 5/5 passed.
- Four output reports: Generated successfully.