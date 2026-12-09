import unittest
from collections import Counter
from build import generate, reconcile

class ReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger, cls.bank, cls.expected = generate()
        cls.rows = reconcile(cls.ledger, cls.bank)

    def test_ground_truth_and_unique_references(self):
        self.assertEqual(len(self.rows), 2412)
        self.assertEqual({r["ref"]:r["status"] for r in self.rows}, self.expected)

    def test_expected_total_by_class(self):
        self.assertEqual(Counter(r["status"] for r in self.rows),
            Counter(Matched=2154, Pending=41, **{
                "Missing bank credit":41,"Amount mismatch":41,"Duplicate bank reference":41,
                "Currency mismatch":41,"Late settlement":41,"Unmatched bank credit":12}))

    def test_no_ambiguous_exposure(self):
        for r in self.rows:
            if r["status"] == "Duplicate bank reference":
                self.assertEqual(r["bank_rows"],2)
                self.assertIsNone(r["bank_minor"])
            if r["status"] not in ("Amount mismatch","Missing bank credit"):
                self.assertIsNone(r["variance_minor"])

    def test_variance_sign_and_pending_boundary(self):
        for r in self.rows:
            if r["status"] == "Amount mismatch":
                self.assertEqual(r["variance_minor"],2500)
                self.assertEqual(r["currency"],r["bank_currency"])
            if r["status"] == "Pending":
                self.assertIn(r["age_days"],(0,1))
            if r["status"] == "Missing bank credit":
                self.assertGreaterEqual(r["age_days"],2)
                self.assertEqual(r["variance_minor"],r["ledger_minor"])

    def test_exact_two_days_is_within_sla(self):
        row = reconcile([("A","2026-11-28","Demo","USD",100)],
                        [("B","A","2026-11-30","USD",100)])[0]
        self.assertEqual(row["status"],"Matched")

if __name__ == "__main__":
    unittest.main()
