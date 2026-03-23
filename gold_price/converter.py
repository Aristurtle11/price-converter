from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

TROY_OUNCE_IN_GRAMS = Decimal("31.1034768")
DISPLAY_PRECISION = Decimal("0.01")


def usd_per_ounce_to_cny_per_gram(
    usd_per_ounce: Decimal,
    usd_cny_rate: Decimal,
) -> Decimal:
    return (usd_per_ounce * usd_cny_rate) / TROY_OUNCE_IN_GRAMS


def cny_per_gram_to_usd_per_ounce(
    cny_per_gram: Decimal,
    usd_cny_rate: Decimal,
) -> Decimal:
    return (cny_per_gram * TROY_OUNCE_IN_GRAMS) / usd_cny_rate


def format_price(value: Decimal) -> str:
    return str(value.quantize(DISPLAY_PRECISION, rounding=ROUND_HALF_UP))
