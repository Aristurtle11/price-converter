from decimal import Decimal
import unittest

from gold_price.converter import (
    cny_per_gram_to_usd_per_ounce,
    format_price,
    usd_per_ounce_to_cny_per_gram,
)


class ConverterTests(unittest.TestCase):
    def test_usd_per_ounce_to_cny_per_gram(self) -> None:
        result = usd_per_ounce_to_cny_per_gram(
            Decimal("3000"),
            Decimal("7.2"),
        )
        self.assertEqual(format_price(result), "694.46")

    def test_cny_per_gram_to_usd_per_ounce(self) -> None:
        cny_price = usd_per_ounce_to_cny_per_gram(
            Decimal("3000"),
            Decimal("7.2"),
        )
        result = cny_per_gram_to_usd_per_ounce(
            cny_price,
            Decimal("7.2"),
        )
        self.assertEqual(format_price(result), "3000.00")

    def test_format_price_rounds_half_up(self) -> None:
        self.assertEqual(format_price(Decimal("1.235")), "1.24")
