import unittest
from decimal import Decimal

from reconcile import load, reconcile


def rows(*items):
    return load({"reference": r, "amount": a, "currency": c} for r, a, c in items)


class ReconcileTests(unittest.TestCase):
    def test_all_matched(self):
        data = rows(("p1", "10.00", "EUR"), ("p2", "5.50", "usd"))
        matched, breaks = reconcile(data, data)
        self.assertEqual((matched, breaks), (2, []))

    def test_missing_on_both_sides(self):
        matched, breaks = reconcile(rows(("p1", "1", "EUR")), rows(("p2", "1", "EUR")))
        self.assertEqual(matched, 0)
        self.assertEqual({(b.kind, b.reference) for b in breaks}, {("missing_in_settlement", "p1"), ("missing_in_ledger", "p2")})

    def test_amount_and_currency_differences(self):
        _, breaks = reconcile(rows(("p1", "10.00", "EUR"), ("p2", "10", "EUR")), rows(("p1", "9.99", "EUR"), ("p2", "10", "GBP")))
        self.assertEqual({(b.kind, b.reference) for b in breaks}, {("amount", "p1"), ("currency", "p2")})

    def test_tolerance(self):
        matched, breaks = reconcile(rows(("p1", "10.00", "EUR")), rows(("p1", "9.99", "EUR")), tolerance=Decimal("0.01"))
        self.assertEqual((matched, breaks), (1, []))

    def test_decimal_precision(self):
        matched, _ = reconcile(rows(("p1", "0.30", "EUR")), rows(("p1", "0.3000", "EUR")))
        self.assertEqual(matched, 1)

    def test_duplicates_are_reported_not_matched(self):
        matched, breaks = reconcile(rows(("p1", "10", "EUR")), rows(("p1", "10", "EUR"), ("p1", "10", "EUR")))
        self.assertEqual(matched, 0)
        self.assertEqual([(b.kind, b.reference) for b in breaks], [("duplicate", "p1")])

    def test_bad_input_is_rejected(self):
        for bad in (("p1", "abc", "EUR"), ("", "1", "EUR"), ("p1", "1", ""), ("p1", "NaN", "EUR")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rows(bad)


if __name__ == "__main__":
    unittest.main()
