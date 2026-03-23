from datetime import datetime, timezone
from decimal import Decimal
import unittest

from gold_price.providers import (
    DataFetchError,
    FallbackFxProvider,
    FrankfurterFxProvider,
    GoldApiProvider,
    OpenExchangeRateProvider,
)


class StubClient:
    def __init__(self, payloads):
        self.payloads = payloads

    def get_json(self, url: str):
        payload = self.payloads[url]
        if isinstance(payload, Exception):
            raise payload
        return payload


class ProvidersTests(unittest.TestCase):
    def test_gold_api_provider_parses_payload(self) -> None:
        client = StubClient(
            {
                GoldApiProvider.url: {
                    "price": 4219.399902,
                    "updatedAt": "2026-03-23T07:46:11Z",
                }
            }
        )
        quote = GoldApiProvider(client=client).fetch()
        self.assertEqual(quote.price_usd_per_ounce, Decimal("4219.399902"))
        self.assertEqual(
            quote.updated_at,
            datetime(2026, 3, 23, 7, 46, 11, tzinfo=timezone.utc),
        )

    def test_open_exchange_rate_provider_parses_payload(self) -> None:
        client = StubClient(
            {
                OpenExchangeRateProvider.url: {
                    "rates": {"CNY": 6.8943},
                    "time_last_update_utc": "Mon, 23 Mar 2026 00:02:31 +0000",
                }
            }
        )
        quote = OpenExchangeRateProvider(client=client).fetch()
        self.assertEqual(quote.usd_cny_rate, Decimal("6.8943"))
        self.assertEqual(
            quote.updated_at,
            datetime(2026, 3, 23, 0, 2, 31, tzinfo=timezone.utc),
        )

    def test_frankfurter_provider_parses_payload(self) -> None:
        client = StubClient(
            {
                FrankfurterFxProvider.url: {
                    "rates": {"CNY": 6.8943},
                    "date": "2026-03-20",
                }
            }
        )
        quote = FrankfurterFxProvider(client=client).fetch()
        self.assertEqual(quote.usd_cny_rate, Decimal("6.8943"))
        self.assertEqual(
            quote.updated_at,
            datetime(2026, 3, 20, 0, 0, tzinfo=timezone.utc),
        )

    def test_fallback_provider_uses_second_provider(self) -> None:
        class FailingProvider:
            def fetch(self):
                raise DataFetchError("primary failed")

        class WorkingProvider:
            def fetch(self):
                return OpenExchangeRateProvider(
                    client=StubClient(
                        {
                            OpenExchangeRateProvider.url: {
                                "rates": {"CNY": 7.01},
                                "time_last_update_utc": "Mon, 23 Mar 2026 00:02:31 +0000",
                            }
                        }
                    )
                ).fetch()

        quote = FallbackFxProvider([FailingProvider(), WorkingProvider()]).fetch()
        self.assertEqual(quote.usd_cny_rate, Decimal("7.01"))

