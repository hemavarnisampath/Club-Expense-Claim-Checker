import os
import sys
import unittest
from pathlib import Path

# Ensure club_expense_claim_checker directory is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from claim_checker import numbers_in, is_valid, check_facts, decide, classify
from ai_helper import extract_claim, extract_amount, extract_category, extract_bill


BUDGETS = {
    "printing": 2000, "food": 4000, "travel": 3000,
    "prizes": 3000, "equipment": 10000, "costumes": 5000,
    "other": 2000
}


class ClaimCheckerTests(unittest.TestCase):
    def test_numbers_in_with_comma(self):
        self.assertEqual(numbers_in("Paid Rs. 1,250 for banners"), [1250.0])

    def test_valid_ai_json(self):
        self.assertTrue(is_valid({
            "amount": 1250, "category": "printing",
            "bill": True, "summary": "Banner printing"
        }))

    def test_invalid_ai_json(self):
        self.assertFalse(is_valid({
            "amount": "many", "category": "printing",
            "bill": "yes", "summary": "A long but invalid answer"
        }))

    def test_amount_must_be_in_note(self):
        checked = check_facts(
            "Bought snacks. Bill attached.",
            {"amount": 500, "category": "food", "bill": True, "summary": "Snacks"}
        )
        self.assertIsNone(checked["amount"])

    def test_missing_bill_overrides_ai(self):
        checked = check_facts(
            "Paid Rs. 350 for travel. No bill.",
            {"amount": 350, "category": "travel", "bill": True, "summary": "Travel"}
        )
        self.assertFalse(checked["bill"])

    def test_needs_more_info(self):
        status, _ = decide(
            {"amount": None, "bill": True, "category": "food"},
            0, 0, BUDGETS
        )
        self.assertEqual(status, "needs_more_info")

    def test_needs_bill(self):
        status, _ = decide(
            {"amount": 300, "bill": False, "category": "food"},
            300, 0, BUDGETS
        )
        self.assertEqual(status, "needs_bill")

    def test_needs_approval(self):
        status, _ = decide(
            {"amount": 6000, "bill": True, "category": "equipment"},
            6000, 0, BUDGETS
        )
        self.assertEqual(status, "needs_approval")

    def test_over_budget(self):
        status, _ = decide(
            {"amount": 2100, "bill": True, "category": "printing"},
            2100, 0, BUDGETS
        )
        self.assertEqual(status, "over_budget")

    def test_ok_to_pay(self):
        status, _ = decide(
            {"amount": 500, "bill": True, "category": "printing"},
            500, 0, BUDGETS
        )
        self.assertEqual(status, "ok_to_pay")

    def test_split_claim_group(self):
        claims = [
            {"id": "A", "club": "Coding Club", "date": "2026-10-01",
             "note": "Rs. 3,000 equipment. Bill attached",
             "amount": 3000, "category": "equipment", "bill": True, "summary": "Equipment"},
            {"id": "B", "club": "Coding Club", "date": "2026-10-01",
             "note": "Rs. 2,500 equipment. Bill attached",
             "amount": 2500, "category": "equipment", "bill": True, "summary": "Equipment"}
        ]
        results = classify(claims, BUDGETS)
        self.assertEqual(results[0]["status"], "needs_approval")
        self.assertEqual(results[1]["status"], "needs_approval")

    # --- TESTS FOR EDGE CASES ---

    def test_missing_receipt_overrides_ai(self):
        """Verifies 'No receipt' (claim C14) forces bill to False."""
        checked = check_facts(
            "Paid Rs. 750 for instrument transport. No receipt",
            {"amount": 750, "category": "travel", "bill": True, "summary": "Transport"}
        )
        self.assertFalse(checked["bill"])

    def test_missing_invoice_overrides_ai(self):
        """Verifies 'without invoice' forces bill to False."""
        checked = check_facts(
            "Equipment repair 1200 without invoice. Urgent work done.",
            {"amount": 1200, "category": "equipment", "bill": True, "summary": "Repair"}
        )
        self.assertFalse(checked["bill"])

    def test_calculation_language_sets_none(self):
        """Verifies unit pricing like '500 per person for 6 people' does not infer a total."""
        checked = check_facts(
            "500 per person for 6 people. Bill attached.",
            {"amount": 3000, "category": "food", "bill": True, "summary": "Food"}
        )
        self.assertIsNone(checked["amount"])

    def test_summary_longer_than_10_words_truncated_safely(self):
        """Verifies summaries > 10 words are safely truncated without losing valid data."""
        data = {
            "amount": 1250,
            "category": "printing",
            "bill": True,
            "summary": "This is a very long summary describing banner printing for the annual cultural fest event"
        }
        self.assertTrue(is_valid(data))
        checked = check_facts("Paid Rs. 1,250 for banner printing. Bill attached.", data)
        self.assertEqual(checked["amount"], 1250.0)
        self.assertTrue(checked["bill"])
        self.assertLessEqual(len(checked["summary"].split()), 10)

    def test_case_insensitive_category_in_decide(self):
        """Verifies uppercase categories check properly against budgets."""
        status, _ = decide(
            {"amount": 500, "bill": True, "category": "PRINTING"},
            500, 0, BUDGETS
        )
        self.assertEqual(status, "ok_to_pay")

        status_over, _ = decide(
            {"amount": 2500, "bill": True, "category": "Printing"},
            2500, 0, BUDGETS
        )
        self.assertEqual(status_over, "over_budget")

    def test_unanalysed_claim_marked_needs_more_info(self):
        """Verifies an unanalysed claim with error is flagged for review, never ok_to_pay."""
        claim = {
            "id": "C99",
            "club": "Coding Club",
            "date": "2026-10-01",
            "amount": None,
            "category": "other",
            "bill": False,
            "summary": "Extraction failed",
            "ai_error": "Extraction failure"
        }
        status, reason = decide(claim, 0, 0, BUDGETS)
        self.assertEqual(status, "needs_more_info")
        self.assertIn("Claim not analysed successfully", reason)

    # --- OFFLINE EXTRACTION TESTS ---

    def test_offline_extraction_normal_claim(self):
        """Tests offline extraction for a standard claim note."""
        note = "Paid Rs. 1,250 for banner printing at Copy Point. Bill attached"
        extracted = extract_claim(note)
        self.assertEqual(extracted["amount"], 1250.0)
        self.assertEqual(extracted["category"], "printing")
        self.assertTrue(extracted["bill"])
        self.assertLessEqual(len(extracted["summary"].split()), 10)

    def test_offline_extraction_no_bill(self):
        """Tests offline extraction correctly flags missing bills."""
        note = "Auto fare to inter-college fest 350. No bill from the auto driver"
        extracted = extract_claim(note)
        self.assertEqual(extracted["amount"], 350.0)
        self.assertEqual(extracted["category"], "travel")
        self.assertFalse(extracted["bill"])

    def test_offline_extraction_no_amount_decided(self):
        """Tests offline extraction returns None when amount is undecided."""
        note = "Need money for our event, amount not yet decided"
        extracted = extract_claim(note)
        self.assertIsNone(extracted["amount"])

    def test_offline_extraction_calculation_avoided(self):
        """Tests offline extraction does not calculate unit prices."""
        note = "500 per person for 6 people. Bill attached."
        extracted = extract_claim(note)
        self.assertIsNone(extracted["amount"])


if __name__ == "__main__":
    unittest.main()
