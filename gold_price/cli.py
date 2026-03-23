from __future__ import annotations

import argparse
import sys
import time
from decimal import Decimal, InvalidOperation

from .converter import format_price
from .providers import (
    DataFetchError,
    FallbackFxProvider,
    FrankfurterFxProvider,
    GoldApiProvider,
    OpenExchangeRateProvider,
)
from .service import GoldPriceService, PriceSnapshot


def parse_positive_decimal(raw: str) -> Decimal:
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("价格必须是数字。") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError("价格必须大于 0。")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Show the London gold price in USD/oz and converted CNY/g.",
    )
    conversion_group = parser.add_mutually_exclusive_group()
    conversion_group.add_argument(
        "--usd",
        type=parse_positive_decimal,
        help="Convert a manually entered London gold price from USD/oz to CNY/g.",
    )
    conversion_group.add_argument(
        "--cny",
        type=parse_positive_decimal,
        help="Convert a manually entered London gold price from CNY/g to USD/oz.",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Refresh prices continuously until interrupted.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="Seconds between screen refreshes in watch mode. Default: 5.",
    )
    parser.add_argument(
        "--gold-refresh",
        type=int,
        default=5,
        help="Seconds before refetching the gold price. Default: 5.",
    )
    parser.add_argument(
        "--fx-refresh",
        type=int,
        default=3600,
        help="Seconds before refetching USD/CNY. Default: 3600.",
    )
    return parser


def build_service(args: argparse.Namespace) -> GoldPriceService:
    fx_provider = FallbackFxProvider(
        [OpenExchangeRateProvider(), FrankfurterFxProvider()],
    )
    return GoldPriceService(
        gold_provider=GoldApiProvider(),
        fx_provider=fx_provider,
        gold_refresh_seconds=args.gold_refresh,
        fx_refresh_seconds=args.fx_refresh,
    )


def render_snapshot(snapshot: PriceSnapshot) -> str:
    gold_price = format_price(snapshot.gold_quote.price_usd_per_ounce)
    cny_price = format_price(snapshot.cny_per_gram)
    return f"伦敦金价：{gold_price} 美元/盎司 -> {cny_price} 元/克"


def render_usd_conversion(usd_per_ounce: Decimal, cny_per_gram: Decimal) -> str:
    usd_price = format_price(usd_per_ounce)
    cny_price = format_price(cny_per_gram)
    return f"伦敦金换算：{usd_price} 美元/盎司 -> {cny_price} 元/克"


def render_cny_conversion(cny_per_gram: Decimal, usd_per_ounce: Decimal) -> str:
    cny_price = format_price(cny_per_gram)
    usd_price = format_price(usd_per_ounce)
    return f"伦敦金换算：{cny_price} 元/克 -> {usd_price} 美元/盎司"


def render_output(args: argparse.Namespace, service: GoldPriceService) -> str:
    if args.usd is not None:
        return render_usd_conversion(
            args.usd,
            service.convert_usd_to_cny_per_gram(args.usd),
        )
    if args.cny is not None:
        return render_cny_conversion(
            args.cny,
            service.convert_cny_to_usd_per_ounce(args.cny),
        )
    return render_snapshot(service.fetch_snapshot())


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.interval <= 0 or args.gold_refresh <= 0 or args.fx_refresh <= 0:
        print("刷新间隔必须是正整数。", file=sys.stderr)
        return 2

    service = build_service(args)

    try:
        if args.watch:
            while True:
                print("\033[2J\033[H", end="")
                print(render_output(args, service))
                time.sleep(args.interval)
        print(render_output(args, service))
        return 0
    except KeyboardInterrupt:
        return 0
    except DataFetchError as exc:
        print(f"获取数据失败：{exc}", file=sys.stderr)
        return 1
