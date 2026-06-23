"""Runnable demonstration of the autonomous supermarket POS engine."""

from __future__ import annotations

from .engine import CheckoutEngine
from .models import Product, TaxRate
from .promotions import BuyNGetMFree, PercentageOffSku


def build_demo_engine() -> CheckoutEngine:
    return CheckoutEngine(
        products=[
            Product("APPLE", "0001", "Apple", 75, 100, tax_category="grocery"),
            Product("BREAD", "0002", "Bread", 299, 25, tax_category="grocery"),
            Product("SODA", "0003", "Soda", 149, 50, tax_category="prepared"),
        ],
        tax_rates={"grocery": TaxRate("grocery", 0), "prepared": TaxRate("prepared", 850)},
        promotions=[BuyNGetMFree("APPLE", 2, 1), PercentageOffSku("SODA", 1000)],
    )


def main() -> None:
    engine = build_demo_engine()
    session = engine.start_session()
    engine.scan(session.id, "0001", quantity=3)
    engine.scan(session.id, "0002")
    engine.scan(session.id, "0003", quantity=2)
    receipt = engine.pay(session.id, tendered_cents=1000)

    print(f"Receipt: {receipt.session_id}")
    for line in receipt.line_items:
        print(f"{line.quantity} x {line.name}: ${line.subtotal_cents / 100:.2f}")
    for discount in receipt.discounts:
        print(f"Discount - {discount.description}: -${discount.amount_cents / 100:.2f}")
    print(f"Tax: ${receipt.tax_cents / 100:.2f}")
    print(f"Total: ${receipt.total_cents / 100:.2f}")
    print(f"Change: ${receipt.change_cents / 100:.2f}")


if __name__ == "__main__":
    main()
