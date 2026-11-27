import csv
from collections import Counter
from pathlib import Path


def write_csv(file_path, fieldnames, rows):
    """Write rows to a CSV file, quoting fields when needed."""
    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_reports(results, budgets, output_folder):
    """Create the four required output files."""
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    payable = [row for row in results if row["status"] == "ok_to_pay"]
    review = [row for row in results if row["status"] != "ok_to_pay"]

    payable_fields = ["id", "club", "date", "amount", "category", "bill", "summary", "note"]
    review_fields = ["id", "club", "date", "amount", "category", "status", "reason", "note"]
    result_fields = [
        "id", "club", "date", "note", "amount", "category",
        "bill", "summary", "status", "reason"
    ]

    write_csv(output_folder / "payable.csv", payable_fields, payable)
    write_csv(output_folder / "review.csv", review_fields, review)
    write_csv(output_folder / "results.csv", result_fields, results)

    counts = Counter(row["status"] for row in results)
    spending = {}
    for row in payable:
        key = (row["club"], row["category"])
        spending[key] = spending.get(key, 0) + row["amount"]

    clubs = sorted({row["club"] for row in results})
    lines = [
        "CLUB EXPENSE CLAIM CHECKER - SUMMARY",
        "=" * 42,
        f"Total claims processed: {len(results)}",
        "",
        "STATUS COUNTS"
    ]

    for status in (
        "ok_to_pay", "needs_bill", "needs_approval",
        "over_budget", "needs_more_info"
    ):
        lines.append(f"{status}: {counts.get(status, 0)}")

    lines.extend(["", "CLUB SPENDING AGAINST CATEGORY LIMITS"])
    for club in clubs:
        lines.append(f"\n{club}")
        for category, limit in sorted(budgets.items()):
            spent = spending.get((club, category), 0)
            lines.append(
                f"  {category}: Rs. {spent:.2f} / Rs. {limit:.2f}"
            )

    lines.extend([
        "",
        "IMPORTANT: ok_to_pay is only an automated recommendation.",
        "The faculty treasurer must inspect the bill and sign every payment.",
        "This program does not make payments."
    ])

    (output_folder / "summary.txt").write_text(
        "\n".join(lines), encoding="utf-8"
    )
