from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from decimal import Decimal
from typing import Any, Protocol
from urllib.error import URLError
from urllib.request import Request, urlopen


class DataFetchError(RuntimeError):
    pass


@dataclass(frozen=True)
class GoldQuote:
    price_usd_per_ounce: Decimal
    updated_at: datetime | None
    source: str


@dataclass(frozen=True)
class FxQuote:
    usd_cny_rate: Decimal
    updated_at: datetime | None
    source: str


class GoldPriceProvider(Protocol):
    def fetch(self) -> GoldQuote:
        ...


class FxRateProvider(Protocol):
    def fetch(self) -> FxQuote:
        ...


class JsonHttpClient:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def get_json(self, url: str) -> dict[str, Any]:
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "gold-price-cli/0.1",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return json.loads(response.read().decode(charset))
        except (OSError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise DataFetchError(f"Failed to fetch JSON from {url}: {exc}") from exc


class GoldApiProvider:
    url = "https://api.gold-api.com/price/XAU"

    def __init__(self, client: JsonHttpClient | None = None) -> None:
        self.client = client or JsonHttpClient()

    def fetch(self) -> GoldQuote:
        payload = self.client.get_json(self.url)
        try:
            price = Decimal(str(payload["price"]))
        except (KeyError, ValueError) as exc:
            raise DataFetchError(f"Unexpected gold payload: {payload}") from exc
        return GoldQuote(
            price_usd_per_ounce=price,
            updated_at=_parse_datetime(payload.get("updatedAt")),
            source=self.url,
        )


class OpenExchangeRateProvider:
    url = "https://open.er-api.com/v6/latest/USD"

    def __init__(self, client: JsonHttpClient | None = None) -> None:
        self.client = client or JsonHttpClient()

    def fetch(self) -> FxQuote:
        payload = self.client.get_json(self.url)
        try:
            rate = Decimal(str(payload["rates"]["CNY"]))
        except (KeyError, ValueError) as exc:
            raise DataFetchError(f"Unexpected FX payload from {self.url}: {payload}") from exc
        return FxQuote(
            usd_cny_rate=rate,
            updated_at=_parse_datetime(payload.get("time_last_update_utc")),
            source=self.url,
        )


class FrankfurterFxProvider:
    url = "https://api.frankfurter.app/latest?from=USD&to=CNY"

    def __init__(self, client: JsonHttpClient | None = None) -> None:
        self.client = client or JsonHttpClient()

    def fetch(self) -> FxQuote:
        payload = self.client.get_json(self.url)
        try:
            rate = Decimal(str(payload["rates"]["CNY"]))
        except (KeyError, ValueError) as exc:
            raise DataFetchError(f"Unexpected FX payload from {self.url}: {payload}") from exc
        return FxQuote(
            usd_cny_rate=rate,
            updated_at=_parse_datetime(payload.get("date")),
            source=self.url,
        )


class FallbackFxProvider:
    def __init__(self, providers: list[FxRateProvider]) -> None:
        self.providers = providers

    def fetch(self) -> FxQuote:
        last_error: Exception | None = None
        for provider in self.providers:
            try:
                return provider.fetch()
            except DataFetchError as exc:
                last_error = exc
        raise DataFetchError(f"All FX providers failed: {last_error}")


def _parse_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        return None
    try:
        if "T" in value:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        elif "," in value:
            dt = parsedate_to_datetime(value)
        else:
            dt = datetime.fromisoformat(f"{value}T00:00:00+00:00")
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

