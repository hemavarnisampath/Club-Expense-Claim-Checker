import re

ALLOWED_CATEGORIES = {
    "printing", "food", "travel", "prizes",
    "equipment", "costumes", "other"
}


def numbers_in(note):
    """Return numbers explicitly written in the note; do not calculate totals."""
    pattern = r"(?<!\w)(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)(?!\w)"
    found = re.findall(pattern, note)
    return [float(value.replace(",", "")) for value in found]


def is_valid(data):
    """Check whether the AI response has the required fields and valid data types."""
    if not isinstance(data, dict):
        return False

    required = {"amount", "category", "bill", "summary"}
    if not required.issubset(data):
        return False

    amount = data["amount"]
    if amount is not None and (
        isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0
    ):
        return False

    category = data["category"]
    if not isinstance(category, str):
        return False
    if category.strip().lower() not in ALLOWED_CATEGORIES:
        return False

    if not isinstance(data["bill"], bool):
        return False

    if not isinstance(data["summary"], str):
        return False

    # Summary length check: check_facts() truncates summaries longer than 10 words
    # to avoid discarding genuine amounts and bill information over minor wordiness.
    return True


def check_facts(note, data):
    """Check AI-extracted amount and bill information against the original note."""
    cleaned = dict(data)

    if not is_valid(cleaned):
        return {
            "amount": None,
            "category": "other",
            "bill": False,
            "summary": "Invalid AI response"
        }

    note_lower = note.lower()
    written_numbers = numbers_in(note)

    # A per-person/unit price plus a quantity is not a written total.
    calculation_language = (
        "per person" in note_lower
        or "each" in note_lower
        or "apiece" in note_lower
        or "per item" in note_lower
    )

    amount = cleaned["amount"]
    if amount is None or not any(abs(float(amount) - number) < 0.001 for number in written_numbers):
        cleaned["amount"] = None
    elif calculation_language and len(written_numbers) > 1:
        cleaned["amount"] = None
    else:
        cleaned["amount"] = float(amount)

    bill_words = ("bill", "receipt", "invoice", "ticket")
    mentions_bill = any(word in note_lower for word in bill_words)
    missing_phrases = (
        "no bill", "without bill", "bill missing", "bill not attached",
        "no receipt", "without receipt", "receipt missing", "receipt not attached",
        "no invoice", "without invoice", "invoice missing", "invoice not attached",
        "no ticket", "without ticket", "ticket missing", "ticket not attached",
        "will attach later", "coming later", "bill will be provided later",
        "receipt will be provided later", "invoice will be provided later"
    )

    if not mentions_bill or any(phrase in note_lower for phrase in missing_phrases):
        cleaned["bill"] = False

    cleaned["category"] = str(cleaned["category"]).strip().lower()
    # Safely truncate summary to at most 10 words
    cleaned["summary"] = " ".join(cleaned["summary"].split()[:10])
    return cleaned


def decide(claim, group_total, spent, budgets):
    """Apply the project's decision rules in the exact required order."""
    # Check if the claim failed AI analysis
    if claim.get("ai_error"):
        return "needs_more_info", f"Claim not analysed successfully: {claim['ai_error']}"

    amount = claim["amount"]

    if amount is None:
        return "needs_more_info", "No clear total amount is written in the note."

    if claim["bill"] is not True:
        return "needs_bill", "Bill, receipt, invoice or ticket is missing."

    if amount > 5000 or group_total > 5000:
        return "needs_approval", "Amount exceeds Rs. 5,000 or may be a split claim."

    category = str(claim.get("category", "")).strip().lower()
    limit = budgets.get(category, 0.0)
    if spent + amount > limit:
        return "over_budget", f"Would exceed the {category} budget of Rs. {limit:.2f}."

    return "ok_to_pay", "All automated checks passed; treasurer must still sign."


def classify(claims, budgets):
    """Validate all claims, detect possible split claims and classify in date order."""
    prepared = []
    grouped_totals = {}

    # Standardize budget keys to lowercase
    normalized_budgets = {
        str(k).strip().lower(): float(v) for k, v in budgets.items()
    }

    for claim in claims:
        facts = check_facts(claim["note"], {
            "amount": claim.get("amount"),
            "category": claim.get("category", "other"),
            "bill": claim.get("bill", False),
            "summary": claim.get("summary", "")
        })
        item = dict(claim)
        item.update(facts)
        # Preserve original ai_error if present
        if "ai_error" in claim:
            item["ai_error"] = claim["ai_error"]
        prepared.append(item)

        if item["amount"] is not None:
            key = (item["club"], item["category"], item["date"])
            grouped_totals[key] = grouped_totals.get(key, 0) + item["amount"]

    # Tuple keys track spending separately for each club and category.
    running_totals = {}
    results = []

    for item in prepared:
        group_key = (item["club"], item["category"], item["date"])
        group_total = grouped_totals.get(group_key, 0)
        budget_key = (item["club"], item["category"])
        spent = running_totals.get(budget_key, 0.0)

        status, reason = decide(item, group_total, spent, normalized_budgets)

        if status == "ok_to_pay":
            running_totals[budget_key] = spent + item["amount"]

        item["status"] = status
        item["reason"] = reason
        item["running_spent"] = running_totals.get(budget_key, spent)
        item["budget_limit"] = normalized_budgets.get(item["category"], 0.0)
        results.append(item)

    return results
