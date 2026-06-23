# Autonomous Supermarket POS Engine

A small, self-contained Python engine that models the core workflow of a supermarket point-of-sale (POS) system. It can price scanned items, apply promotions, manage inventory, calculate tax, accept payments, and produce receipts.

The engine is intentionally framework-free so it can be embedded in kiosks, APIs, desktop apps, or automated checkout agents.

## Features

- Product catalog with SKU, barcode, department, price, tax category, and stock levels.
- Autonomous checkout session lifecycle: scan, void, subtotal, payment, receipt.
- Promotion engine with buy-N-get-M-free and percentage discount rules.
- Inventory reservation and commit/rollback behavior.
- Tax calculation by category.
- Payment validation and change calculation.
- Audit-friendly receipt and transaction models.

## Quick start

```bash
python -m supermarket_pos.demo
```

## Run tests

```bash
python -m unittest discover -s tests
```

## Example

```python
from supermarket_pos.engine import CheckoutEngine
from supermarket_pos.models import Product, TaxRate

engine = CheckoutEngine(
    products=[Product(sku="MILK", barcode="111", name="Milk", price_cents=399, stock=10)],
    tax_rates={"grocery": TaxRate(name="grocery", rate_basis_points=0)},
)

session = engine.start_session()
engine.scan(session.id, "111")
receipt = engine.pay(session.id, tendered_cents=500)
print(receipt.total_cents)
```
