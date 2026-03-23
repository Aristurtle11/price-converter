from datetime import datetime, timedelta, timezone
from decimal import Decimal
import unittest

from gold_price.providers import FxQuote, GoldQuote
from gold_price.service import GoldPriceService


class MutableClock:
    def __init__(self, current: datetime) -> None:
        self.current = current

    def now(self) -> datetime:
        return self.current

    def advance(self, seconds: int) -> None:
        self.current += timedelta(seconds=seconds)


class CountingGoldProvider:
    def __init__(self) -> None:
        self.calls = 0

    def fetch(self) -> GoldQuote:
        self.calls += 1
        return GoldQuote(
            price_usd_per_ounce=Decimal("3000") + Decimal(str(self.calls)),
            updated_at=None,
            source="gold",
        )


class CountingFxProvider:
    def __init__(self) -> None:
        self.calls = 0

    def fetch(self) -> FxQuote:
        self.calls += 1
        return FxQuote(
            usd_cny_rate=Decimal("7.2") + Decimal("0.1") * self.calls,
            updated_at=None,
            source="fx",
        )


class ServiceTests(unittest.TestCase):
    def test_service_reuses_cache_until_ttl_expires(self) -> None:
        clock = MutableClock(datetime(2026, 3, 23, 0, 0, tzinfo=timezone.utc))
        gold_provider = CountingGoldProvider()
        fx_provider = CountingFxProvider()
        service = GoldPriceService(
            gold_provider=gold_provider,
            fx_provider=fx_provider,
            gold_refresh_seconds=5,
            fx_refresh_seconds=60,
            now=clock.now,
        )

        first = service.fetch_snapshot()
        second = service.fetch_snapshot()

        self.assertEqual(gold_provider.calls, 1)
        self.assertEqual(fx_provider.calls, 1)
        self.assertEqual(first.gold_quote.price_usd_per_ounce, second.gold_quote.price_usd_per_ounce)
        self.assertEqual(first.fx_quote.usd_cny_rate, second.fx_quote.usd_cny_rate)

        clock.advance(6)
        third = service.fetch_snapshot()
        self.assertEqual(gold_provider.calls, 2)
        self.assertEqual(fx_provider.calls, 1)
        self.assertNotEqual(first.gold_quote.price_usd_per_ounce, third.gold_quote.price_usd_per_ounce)

        clock.advance(60)
        service.fetch_snapshot()
        self.assertEqual(fx_provider.calls, 2)

    def test_manual_conversion_only_uses_fx_provider(self) -> None:
        clock = MutableClock(datetime(2026, 3, 23, 0, 0, tzinfo=timezone.utc))
        gold_provider = CountingGoldProvider()
        fx_provider = CountingFxProvider()
        service = GoldPriceService(
            gold_provider=gold_provider,
            fx_provider=fx_provider,
            gold_refresh_seconds=5,
            fx_refresh_seconds=60,
            now=clock.now,
        )

        usd_to_cny = service.convert_usd_to_cny_per_gram(Decimal("3000"))
        cny_to_usd = service.convert_cny_to_usd_per_ounce(usd_to_cny)

        self.assertEqual(gold_provider.calls, 0)
        self.assertEqual(fx_provider.calls, 1)
        self.assertEqual(cny_to_usd.quantize(Decimal("0.01")), Decimal("3000.00"))
