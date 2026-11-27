from claim_checker import classify

BUDGETS = {
    "printing": 2000,
    "food": 4000,
    "travel": 3000,
    "prizes": 3000,
    "equipment": 10000,
    "costumes": 5000,
    "other": 2000
}

# Five fixed examples: one for each required status.
# These prepared AI fields let us test Python decisions without using API credits.
TEST_CLAIMS = [
    {
        "id": "E01", "club": "Test Club A", "date": "2026-11-01",
        "note": "Amount not mentioned. Bill attached.",
        "amount": None, "category": "food", "bill": True, "summary": "Food"
    },
    {
        "id": "E02", "club": "Test Club B", "date": "2026-11-01",
        "note": "Paid Rs. 300 for travel. No bill.",
        "amount": 300, "category": "travel", "bill": False, "summary": "Travel"
    },
    {
        "id": "E03", "club": "Test Club C", "date": "2026-11-01",
        "note": "Paid Rs. 6,000 for equipment. Bill attached.",
        "amount": 6000, "category": "equipment", "bill": True, "summary": "Equipment"
    },
    {
        "id": "E04", "club": "Test Club D", "date": "2026-11-01",
        "note": "Paid Rs. 2,100 for printing. Bill attached.",
        "amount": 2100, "category": "printing", "bill": True, "summary": "Printing"
    },
    {
        "id": "E05", "club": "Test Club E", "date": "2026-11-01",
        "note": "Paid Rs. 500 for snacks. Bill attached.",
        "amount": 500, "category": "food", "bill": True, "summary": "Snacks"
    }
]

EXPECTED = {
    "E01": "needs_more_info",
    "E02": "needs_bill",
    "E03": "needs_approval",
    "E04": "over_budget",
    "E05": "ok_to_pay"
}


def run_evaluation():
    results = classify(TEST_CLAIMS, BUDGETS)
    passed = 0

    print("EVALUATION HARNESS")
    print("-" * 65)
    for result in results:
        expected = EXPECTED[result["id"]]
        actual = result["status"]
        success = expected == actual
        if success:
            passed += 1
        print(
            f"{result['id']}: expected={expected}, actual={actual}, "
            f"{'PASS' if success else 'FAIL'}"
        )

    print("-" * 65)
    print(f"Passed: {passed}/{len(EXPECTED)}")
    return passed == len(EXPECTED)


if __name__ == "__main__":
    success = run_evaluation()
    raise SystemExit(0 if success else 1)
