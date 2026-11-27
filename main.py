
import csv
import json
import time
from pathlib import Path
from dotenv import load_dotenv

from ai_helper import extract_claim
from claim_checker import classify
from reports import write_reports

BASE_DIR = Path(__file__).resolve().parent
CHECKPOINT_FILE = BASE_DIR / "checkpoint.json"

BATCH_SIZE = 5


def read_claims(file_path):
    """Read claims from claims.csv."""

    claims = []

    with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        required = {"id", "club", "date", "note"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError(
                "claims.csv must contain: id, club, date, note"
            )

        for row in reader:
            claims.append({
                "id": row["id"].strip(),
                "club": row["club"].strip(),
                "date": row["date"].strip(),
                "note": row["note"].strip()
            })

    return claims


def read_budgets(file_path):
    """Read category budgets."""

    budgets = {}

    with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            budgets[row["category"].strip().lower()] = float(
                row["limit_per_club"]
            )

    return budgets


def load_checkpoint():
    """Load saved Gemini extractions."""

    if not CHECKPOINT_FILE.exists():
        return {}

    with open(CHECKPOINT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid checkpoint.json format.")

    return data


def save_checkpoint(checkpoint):
    """Save successful extractions immediately."""

    temp_file = BASE_DIR / "checkpoint.tmp"

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(checkpoint, file, indent=4)

    temp_file.replace(CHECKPOINT_FILE)


def extract_with_retry(note, prompt_path):
    """Retry temporary Gemini 503 errors."""

    for attempt in range(3):

        try:
            return extract_claim(note, prompt_path)

        except Exception as error:

            message = str(error)

            temporary_error = (
                "503" in message or "UNAVAILABLE" in message
            )

            if not temporary_error or attempt == 2:
                raise

            wait_time = 2 ** (attempt + 1)

            print(
                f"\nGemini is busy. Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)


def display_extraction_table(rows):
    """Display the current batch in table format."""

    print("\n" + "=" * 100)
    print("                 GEMINI EXTRACTION RESULTS")
    print("=" * 100)

    print(
        f"{'ID':<6} | {'Club':<17} | {'Amount':<15} | "
        f"{'Category':<12} | {'Bill':<6} | Summary"
    )

    print("-" * 100)

    for row in rows:

        amount = row["amount"]

        amount_text = (
            f"Rs.{amount:,.2f}" if amount is not None else "None"
        )

        bill_text = "Yes" if row["bill"] else "No"

        print(
            f"{row['id']:<6} | "
            f"{row['club'][:17]:<17} | "
            f"{amount_text:<15} | "
            f"{row['category']:<12} | "
            f"{bill_text:<6} | "
            f"{row['summary']}"
        )

    print("=" * 100)


def display_final_results(results):
    """Display final decision results in table format."""

    print("\n" + "=" * 115)
    print("                    FINAL CLAIM CHECKING RESULTS")
    print("=" * 115)

    print(
        f"{'ID':<6} | {'Club':<16} | {'Date':<10} | "
        f"{'Amount':<14} | {'Category':<11} | "
        f"{'Bill':<5} | {'Status':<17} | Reason"
    )

    print("-" * 115)

    for row in results:

        amount = row["amount"]

        amount_text = (
            f"Rs.{amount:,.2f}" if amount is not None else "None"
        )

        bill_text = "Yes" if row["bill"] else "No"

        reason = str(row["reason"])

        print(
            f"{row['id']:<6} | "
            f"{row['club'][:16]:<16} | "
            f"{row['date']:<10} | "
            f"{amount_text:<14} | "
            f"{row['category']:<11} | "
            f"{bill_text:<5} | "
            f"{row['status']:<17} | "
            f"{reason[:35]}"
        )

    print("=" * 115)

    statuses = [
        ("ok_to_pay", "OK to Pay"),
        ("needs_bill", "Needs Bill"),
        ("needs_approval", "Needs Approval"),
        ("over_budget", "Over Budget"),
        ("needs_more_info", "Needs More Information")
    ]

    print("\nFINAL SUMMARY")
    print("-" * 45)
    print(f"Total Claims Processed : {len(results)}")

    for status, label in statuses:
        count = sum(
            1 for row in results if row["status"] == status
        )
        print(f"{label:<25}: {count}")

    print("-" * 45)


def main():

    load_dotenv(BASE_DIR / ".env")

    claims_path = BASE_DIR / "claims.csv"
    budgets_path = BASE_DIR / "budgets.csv"
    prompt_path = BASE_DIR / "system_prompt.txt"

    try:

        claims = read_claims(claims_path)
        budgets = read_budgets(budgets_path)
        checkpoint = load_checkpoint()

        if not claims:
            print("No claims found.")
            return

        print("\n" + "=" * 65)
        print("              CLUB EXPENSE CLAIM CHECKER")
        print("=" * 65)

        print(f"Total claims: {len(claims)}")
        print(f"Claims per run: {BATCH_SIZE}")
        print("Mode: Google Gemini LLM Extraction")
        print("Checkpoint: Enabled")
        print("=" * 65)

        # Identify claims that still need extraction.
        pending_claims = []

        for claim in claims:

            saved = checkpoint.get(claim["id"])

            if (
                isinstance(saved, dict)
                and saved.get("note") == claim["note"]
                and isinstance(saved.get("data"), dict)
                and set(saved["data"].keys()) == {
                    "amount", "category", "bill", "summary"
                }
            ):
                continue

            pending_claims.append(claim)

        print(
            f"\nAlready saved: {len(claims) - len(pending_claims)}"
        )
        print(f"Remaining claims: {len(pending_claims)}")

        # Select only five new claims for this run.
        current_batch = pending_claims[:BATCH_SIZE]

        batch_results = []

        if current_batch:

            print(
                f"\nProcessing {len(current_batch)} claims "
                "in this run...\n"
            )

            for claim in current_batch:

                print(
                    f"Checking {claim['id']} - {claim['club']}... ",
                    end="",
                    flush=True
                )

                try:

                    ai_data = extract_with_retry(
                        claim["note"],
                        prompt_path
                    )

                    # Save extraction immediately.
                    checkpoint[claim["id"]] = {
                        "note": claim["note"],
                        "data": ai_data
                    }

                    save_checkpoint(checkpoint)

                    result = dict(claim)
                    result.update(ai_data)

                    batch_results.append(result)

                    amount = result["amount"]

                    amount_text = (
                        f"Rs.{amount:,.2f}"
                        if amount is not None
                        else "None"
                    )

                    bill_text = (
                        "Yes" if result["bill"] else "No"
                    )

                    print(
                        f"[{result['category']}, "
                        f"{amount_text}, Bill: {bill_text}]"
                    )

                except Exception as error:

                    print(f"\nGemini extraction failed: {error}")
                    print(
                        "Successful extractions are saved in "
                        "checkpoint.json."
                    )
                    print(
                        "Run main.py again to continue."
                    )
                    return

            display_extraction_table(batch_results)

        else:
            print("\nAll claims have already been extracted.")

        # Check whether all claims have been extracted.
        remaining = []

        for claim in claims:

            saved = checkpoint.get(claim["id"])

            if not (
                isinstance(saved, dict)
                and saved.get("note") == claim["note"]
                and isinstance(saved.get("data"), dict)
                and set(saved["data"].keys()) == {
                    "amount", "category", "bill", "summary"
                }
            ):
                remaining.append(claim)

        if remaining:

            completed = len(claims) - len(remaining)

            print("\nBatch completed successfully.")
            print(f"Claims extracted so far: {completed}/{len(claims)}")
            print(f"Claims remaining: {len(remaining)}")
            print("\nRun this command again for the next batch:")
            print("python main.py")

            return

        # Rebuild the complete claim list from the checkpoint.
        enriched_claims = []

        for claim in claims:

            result = dict(claim)
            result.update(checkpoint[claim["id"]]["data"])

            enriched_claims.append(result)

        # Apply Python decision rules to ALL claims together.
        # This preserves checks involving combined claims and budgets.
        results = classify(enriched_claims, budgets)

        display_final_results(results)

        write_reports(results, budgets, BASE_DIR)

        print("\nAll claims processed successfully!")
        print("Reports generated:")
        print("1. payable.csv")
        print("2. review.csv")
        print("3. results.csv")
        print("4. summary.txt")

        print("\nIMPORTANT:")
        print("The faculty treasurer must inspect original bills")
        print("and sign every payment before disbursement.")

    except FileNotFoundError as error:
        print("\nFile not found:", error.filename)

    except (ValueError, csv.Error, json.JSONDecodeError) as error:
        print("\nInput or checkpoint problem:", error)


if __name__ == "__main__":
    main()
