from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Callable, Generic, TypeVar

from .converter import cny_per_gram_to_usd_per_ounce, usd_per_ounce_to_cny_per_gram
from .providers import FxQuote, FxRateProvider, GoldPriceProvider, GoldQuote


T = TypeVar("T")


class TimedCache(Generic[T]):
    def __init__(
        self,
        fetcher: Callable[[], T],
        max_age: timedelta,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.fetcher = fetcher
        self.max_age = max_age
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._value: T | None = None
        self._fetched_at: datetime | None = None

    def get(self) -> T:
        now = self._now()
        if self._value is None or self._fetched_at is None:
            return self._refresh(now)
        if now - self._fetched_at >= self.max_age:
            return self._refresh(now)
        return self._value

    def _refresh(self, now: datetime) -> T:
        self._value = self.fetcher()
        self._fetched_at = now
        return self._value


@dataclass(frozen=True)
class PriceSnapshot:
    gold_quote: GoldQuote
    fx_quote: FxQuote
    cny_per_gram: Decimal


class GoldPriceService:
    def __init__(
        self,
        gold_provider: GoldPriceProvider,
        fx_provider: FxRateProvider,
        gold_refresh_seconds: int = 5,
        fx_refresh_seconds: int = 3600,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.gold_cache = TimedCache(
            gold_provider.fetch,
            timedelta(seconds=gold_refresh_seconds),
            now=now,
        )
        self.fx_cache = TimedCache(
            fx_provider.fetch,
            timedelta(seconds=fx_refresh_seconds),
            now=now,
        )

    def fetch_snapshot(self) -> PriceSnapshot:
        gold_quote = self.gold_cache.get()
        fx_quote = self.fx_cache.get()
        return PriceSnapshot(
            gold_quote=gold_quote,
            fx_quote=fx_quote,
            cny_per_gram=usd_per_ounce_to_cny_per_gram(
                gold_quote.price_usd_per_ounce,
                fx_quote.usd_cny_rate,
            ),
        )

    def convert_usd_to_cny_per_gram(self, usd_per_ounce: Decimal) -> Decimal:
        fx_quote = self.fx_cache.get()
        return usd_per_ounce_to_cny_per_gram(usd_per_ounce, fx_quote.usd_cny_rate)

    def convert_cny_to_usd_per_ounce(self, cny_per_gram: Decimal) -> Decimal:
        fx_quote = self.fx_cache.get()
        return cny_per_gram_to_usd_per_ounce(cny_per_gram, fx_quote.usd_cny_rate)
