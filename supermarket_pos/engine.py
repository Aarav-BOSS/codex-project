"""Autonomous checkout engine for supermarket POS workflows."""

from __future__ import annotations

from collections import defaultdict

from .models import CheckoutSession, LineItem, Product, SessionState, TaxRate, TransactionReceipt
from .promotions import Promotion


class CheckoutEngine:
    """Coordinate catalog, basket, inventory, promotions, taxes, and payment."""

    def __init__(
        self,
        products: list[Product],
        tax_rates: dict[str, TaxRate],
        promotions: list[Promotion] | None = None,
    ) -> None:
        self._products_by_barcode = {product.barcode: product for product in products}
        self._products_by_sku = {product.sku: product for product in products}
        self._stock = {product.sku: product.stock for product in products}
        self._tax_rates = tax_rates
        self._promotions = promotions or []
        self._sessions: dict[str, CheckoutSession] = {}
        if len(self._products_by_barcode) != len(products):
            raise ValueError("product barcodes must be unique")
        if len(self._products_by_sku) != len(products):
            raise ValueError("product SKUs must be unique")

    def start_session(self) -> CheckoutSession:
        session = CheckoutSession()
        self._sessions[session.id] = session
        return session

    def scan(self, session_id: str, barcode: str, quantity: int = 1) -> LineItem:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        session = self._require_open_session(session_id)
        product = self._products_by_barcode.get(barcode)
        if product is None:
            raise KeyError(f"unknown barcode: {barcode}")
        if self._stock[product.sku] < quantity:
            raise ValueError(f"insufficient stock for {product.sku}")

        self._stock[product.sku] -= quantity
        session.items[product.sku] = session.items.get(product.sku, 0) + quantity
        return self._line_for(product, session.items[product.sku])

    def void(self, session_id: str, sku: str, quantity: int = 1) -> None:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        session = self._require_open_session(session_id)
        current_quantity = session.items.get(sku, 0)
        if current_quantity < quantity:
            raise ValueError(f"cannot void {quantity} units of {sku}")
        remaining = current_quantity - quantity
        if remaining:
            session.items[sku] = remaining
        else:
            del session.items[sku]
        self._stock[sku] += quantity

    def quote(self, session_id: str) -> TransactionReceipt:
        session = self._require_session(session_id)
        line_items = self._line_items(session)
        discounts = tuple(discount for promo in self._promotions for discount in promo.apply(line_items))
        subtotal = sum(line.subtotal_cents for line in line_items)
        discount_total = sum(discount.amount_cents for discount in discounts)
        taxable_by_category: dict[str, int] = defaultdict(int)
        for line in line_items:
            taxable_by_category[line.tax_category] += line.subtotal_cents
        tax = sum(self._tax_rates.get(category, TaxRate(category, 0)).tax_for(amount) for category, amount in taxable_by_category.items())
        total = max(0, subtotal - discount_total + tax)
        return TransactionReceipt(
            session_id=session.id,
            line_items=line_items,
            discounts=discounts,
            subtotal_cents=subtotal,
            discount_cents=discount_total,
            tax_cents=tax,
            total_cents=total,
            tendered_cents=0,
            change_cents=0,
        )

    def pay(self, session_id: str, tendered_cents: int) -> TransactionReceipt:
        session = self._require_open_session(session_id)
        receipt = self.quote(session_id)
        if tendered_cents < receipt.total_cents:
            raise ValueError("tendered amount is less than total")
        session.state = SessionState.PAID
        return TransactionReceipt(
            session_id=receipt.session_id,
            line_items=receipt.line_items,
            discounts=receipt.discounts,
            subtotal_cents=receipt.subtotal_cents,
            discount_cents=receipt.discount_cents,
            tax_cents=receipt.tax_cents,
            total_cents=receipt.total_cents,
            tendered_cents=tendered_cents,
            change_cents=tendered_cents - receipt.total_cents,
        )

    def cancel(self, session_id: str) -> None:
        session = self._require_open_session(session_id)
        for sku, quantity in session.items.items():
            self._stock[sku] += quantity
        session.items.clear()
        session.state = SessionState.CANCELLED

    def stock_for(self, sku: str) -> int:
        return self._stock[sku]

    def _require_session(self, session_id: str) -> CheckoutSession:
        try:
            return self._sessions[session_id]
        except KeyError as exc:
            raise KeyError(f"unknown session: {session_id}") from exc

    def _require_open_session(self, session_id: str) -> CheckoutSession:
        session = self._require_session(session_id)
        if session.state is not SessionState.OPEN:
            raise ValueError(f"session is {session.state.value}")
        return session

    def _line_items(self, session: CheckoutSession) -> tuple[LineItem, ...]:
        return tuple(self._line_for(self._products_by_sku[sku], quantity) for sku, quantity in sorted(session.items.items()))

    @staticmethod
    def _line_for(product: Product, quantity: int) -> LineItem:
        return LineItem(product.sku, product.name, product.price_cents, quantity, product.tax_category)
