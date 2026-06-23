"""Domain models for the supermarket POS engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class SessionState(str, Enum):
    """Lifecycle states for a checkout session."""

    OPEN = "open"
    PAID = "paid"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Product:
    """A sellable supermarket product."""

    sku: str
    barcode: str
    name: str
    price_cents: int
    stock: int
    department: str = "grocery"
    tax_category: str = "grocery"

    def __post_init__(self) -> None:
        if self.price_cents < 0:
            raise ValueError("price_cents cannot be negative")
        if self.stock < 0:
            raise ValueError("stock cannot be negative")


@dataclass(frozen=True)
class TaxRate:
    """Tax rate expressed in basis points, where 10000 is 100%."""

    name: str
    rate_basis_points: int

    def tax_for(self, amount_cents: int) -> int:
        return round(amount_cents * self.rate_basis_points / 10000)


@dataclass(frozen=True)
class LineItem:
    """A product and quantity currently in the basket."""

    sku: str
    name: str
    unit_price_cents: int
    quantity: int
    tax_category: str

    @property
    def subtotal_cents(self) -> int:
        return self.unit_price_cents * self.quantity


@dataclass(frozen=True)
class Discount:
    """A discount applied by the promotion engine."""

    description: str
    amount_cents: int
    sku: str | None = None

    def __post_init__(self) -> None:
        if self.amount_cents < 0:
            raise ValueError("discount amount cannot be negative")


@dataclass
class CheckoutSession:
    """Mutable checkout session tracked by the autonomous engine."""

    id: str = field(default_factory=lambda: uuid4().hex)
    state: SessionState = SessionState.OPEN
    items: dict[str, int] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class TransactionReceipt:
    """Final immutable receipt for a paid transaction."""

    session_id: str
    line_items: tuple[LineItem, ...]
    discounts: tuple[Discount, ...]
    subtotal_cents: int
    discount_cents: int
    tax_cents: int
    total_cents: int
    tendered_cents: int
    change_cents: int
    paid_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
