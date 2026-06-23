"""Promotion rules used by the supermarket POS engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .models import Discount, LineItem


class Promotion(Protocol):
    """Protocol for basket-level promotion rules."""

    def apply(self, lines: tuple[LineItem, ...]) -> tuple[Discount, ...]:
        """Return discounts for the supplied line items."""


@dataclass(frozen=True)
class BuyNGetMFree:
    """Buy a configured quantity of one SKU and receive units free."""

    sku: str
    buy_quantity: int
    free_quantity: int
    description: str | None = None

    def apply(self, lines: tuple[LineItem, ...]) -> tuple[Discount, ...]:
        if self.buy_quantity <= 0 or self.free_quantity <= 0:
            raise ValueError("promotion quantities must be positive")

        for line in lines:
            if line.sku != self.sku:
                continue
            group_size = self.buy_quantity + self.free_quantity
            free_units = (line.quantity // group_size) * self.free_quantity
            if free_units == 0:
                return ()
            label = self.description or f"Buy {self.buy_quantity} get {self.free_quantity} free"
            return (Discount(label, free_units * line.unit_price_cents, self.sku),)
        return ()


@dataclass(frozen=True)
class PercentageOffSku:
    """Apply a percentage discount to every unit of a SKU."""

    sku: str
    percent_basis_points: int
    description: str | None = None

    def apply(self, lines: tuple[LineItem, ...]) -> tuple[Discount, ...]:
        if not 0 <= self.percent_basis_points <= 10000:
            raise ValueError("percent_basis_points must be between 0 and 10000")

        discounts: list[Discount] = []
        for line in lines:
            if line.sku == self.sku:
                amount = round(line.subtotal_cents * self.percent_basis_points / 10000)
                if amount:
                    label = self.description or f"{self.percent_basis_points / 100:.0f}% off {line.name}"
                    discounts.append(Discount(label, amount, self.sku))
        return tuple(discounts)
