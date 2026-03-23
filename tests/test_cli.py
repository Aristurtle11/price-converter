from decimal import Decimal
from io import StringIO
import contextlib
import unittest
from unittest.mock import patch

from gold_price.cli import (
    main,
    render_cny_conversion,
    render_snapshot,
    render_usd_conversion,
)
from gold_price.providers import FxQuote, GoldQuote
from gold_price.service import PriceSnapshot


class StubService:
    def fetch_snapshot(self) -> PriceSnapshot:
        return PriceSnapshot(
            gold_quote=GoldQuote(
                price_usd_per_ounce=Decimal("4219.399902"),
                updated_at=None,
                source="gold",
            ),
            fx_quote=FxQuote(
                usd_cny_rate=Decimal("6.8943"),
                updated_at=None,
                source="fx",
            ),
            cny_per_gram=Decimal("934.9234"),
        )

    def convert_usd_to_cny_per_gram(self, usd_per_ounce: Decimal) -> Decimal:
        if usd_per_ounce == Decimal("4219.40"):
            return Decimal("934.9234")
        return Decimal("900.0000")

    def convert_cny_to_usd_per_ounce(self, cny_per_gram: Decimal) -> Decimal:
        if cny_per_gram == Decimal("934.92"):
            return Decimal("4219.399902")
        return Decimal("4000.0000")


class CliTests(unittest.TestCase):
    def test_render_snapshot_outputs_single_line(self) -> None:
        snapshot = StubService().fetch_snapshot()
        self.assertEqual(
            render_snapshot(snapshot),
            "伦敦金价：4219.40 美元/盎司 -> 934.92 元/克",
        )

    def test_render_usd_conversion_outputs_single_line(self) -> None:
        self.assertEqual(
            render_usd_conversion(Decimal("4219.40"), Decimal("934.9234")),
            "伦敦金换算：4219.40 美元/盎司 -> 934.92 元/克",
        )

    def test_render_cny_conversion_outputs_single_line(self) -> None:
        self.assertEqual(
            render_cny_conversion(Decimal("934.92"), Decimal("4219.399902")),
            "伦敦金换算：934.92 元/克 -> 4219.40 美元/盎司",
        )

    def test_main_prints_snapshot(self) -> None:
        stdout = StringIO()
        with patch("gold_price.cli.build_service", return_value=StubService()):
            with contextlib.redirect_stdout(stdout):
                exit_code = main([])

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            stdout.getvalue().strip(),
            "伦敦金价：4219.40 美元/盎司 -> 934.92 元/克",
        )

    def test_main_watch_prints_and_stops_on_keyboard_interrupt(self) -> None:
        stdout = StringIO()
        with patch("gold_price.cli.build_service", return_value=StubService()):
            with patch("gold_price.cli.time.sleep", side_effect=KeyboardInterrupt):
                with contextlib.redirect_stdout(stdout):
                    exit_code = main(["--watch", "--interval", "1"])

        self.assertEqual(exit_code, 0)
        self.assertIn(
            "伦敦金价：4219.40 美元/盎司 -> 934.92 元/克",
            stdout.getvalue(),
        )

    def test_main_prints_usd_conversion(self) -> None:
        stdout = StringIO()
        with patch("gold_price.cli.build_service", return_value=StubService()):
            with contextlib.redirect_stdout(stdout):
                exit_code = main(["--usd", "4219.40"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            stdout.getvalue().strip(),
            "伦敦金换算：4219.40 美元/盎司 -> 934.92 元/克",
        )

    def test_main_prints_cny_conversion(self) -> None:
        stdout = StringIO()
        with patch("gold_price.cli.build_service", return_value=StubService()):
            with contextlib.redirect_stdout(stdout):
                exit_code = main(["--cny", "934.92"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            stdout.getvalue().strip(),
            "伦敦金换算：934.92 元/克 -> 4219.40 美元/盎司",
        )

    def test_main_rejects_invalid_interval(self) -> None:
        stderr = StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = main(["--interval", "0"])

        self.assertEqual(exit_code, 2)
        self.assertIn("刷新间隔必须是正整数", stderr.getvalue())
