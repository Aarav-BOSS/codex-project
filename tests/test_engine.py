import unittest

from supermarket_pos.engine import CheckoutEngine
from supermarket_pos.models import Product, TaxRate
from supermarket_pos.promotions import BuyNGetMFree, PercentageOffSku


class CheckoutEngineTest(unittest.TestCase):
    def build_engine(self):
        return CheckoutEngine(
            products=[
                Product("APPLE", "0001", "Apple", 100, 10),
                Product("SODA", "0002", "Soda", 200, 5, tax_category="prepared"),
            ],
            tax_rates={"grocery": TaxRate("grocery", 0), "prepared": TaxRate("prepared", 1000)},
            promotions=[BuyNGetMFree("APPLE", 2, 1), PercentageOffSku("SODA", 2500)],
        )

    def test_scan_quote_and_pay_with_promotions_tax_and_change(self):
        engine = self.build_engine()
        session = engine.start_session()

        engine.scan(session.id, "0001", 3)
        engine.scan(session.id, "0002", 2)
        receipt = engine.pay(session.id, 1000)

        self.assertEqual(receipt.subtotal_cents, 700)
        self.assertEqual(receipt.discount_cents, 200)
        self.assertEqual(receipt.tax_cents, 40)
        self.assertEqual(receipt.total_cents, 540)
        self.assertEqual(receipt.change_cents, 460)
        self.assertEqual(engine.stock_for("APPLE"), 7)

    def test_cancel_restores_reserved_inventory(self):
        engine = self.build_engine()
        session = engine.start_session()

        engine.scan(session.id, "0001", 4)
        engine.cancel(session.id)

        self.assertEqual(engine.stock_for("APPLE"), 10)
        with self.assertRaises(ValueError):
            engine.scan(session.id, "0001")

    def test_rejects_unknown_barcode_and_insufficient_payment(self):
        engine = self.build_engine()
        session = engine.start_session()

        with self.assertRaises(KeyError):
            engine.scan(session.id, "missing")
        engine.scan(session.id, "0002")
        with self.assertRaises(ValueError):
            engine.pay(session.id, 1)


if __name__ == "__main__":
    unittest.main()
