#!/usr/bin/env python3
"""주보 차트 갱신 스크립트.

원본 PDF(한화투자증권 「디지털자산 Weekly」)의 Weekly Tracker 차트를
Glassnode API 데이터로 재생성한다.

사용법
------
    export GLASSNODE_API_KEY=...            # studio.glassnode.com 계정의 API 키
    pip install requests matplotlib
    python scripts/update_glassnode_charts.py --weeks 13 --out reports/weekly/charts

CSV 로 대신할 경우 (API 키가 없을 때)
------------------------------------
    studio.glassnode.com/charts/market.PriceUsdClose?a=BTC 에서 우측 상단
    Download > CSV 로 내려받아 아래처럼 넘긴다.

    python scripts/update_glassnode_charts.py --csv btc=~/Downloads/btc.csv --csv eth=~/Downloads/eth.csv

주의: 네트워크가 차단된 환경(예: 사내 프록시, 원격 에이전트 컨테이너)에서는
API 호출이 실패한다. 그 경우 CSV 모드를 사용할 것.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.glassnode.com/v1/metrics"

# (파일명, 차트 제목, Glassnode 엔드포인트, 자산)
SERIES = {
    "btc_price": ("BTC 가격", "market/price_usd_close", "BTC"),
    "eth_price": ("ETH 가격", "market/price_usd_close", "ETH"),
    "btc_funding": ("BTC 무기한 선물 펀딩비", "derivatives/futures_funding_rate_perpetual", "BTC"),
    "btc_oi": ("BTC 무기한 선물 미결제약정", "derivatives/futures_open_interest_perpetual_sum", "BTC"),
    "btc_iv_1m": ("BTC 옵션 ATM 내재변동성(1개월)", "derivatives/options_atm_implied_volatility_1_month", "BTC"),
    "btc_skew_1m": ("BTC 옵션 25 Delta Skew(1개월)", "derivatives/options_25delta_skew_1_month", "BTC"),
    "btc_dominance": ("BTC 도미넌스", "market/marketcap_dominance", "BTC"),
}


def fetch(endpoint: str, asset: str, since: datetime, key: str):
    import requests

    r = requests.get(
        f"{API}/{endpoint}",
        params={"a": asset, "s": int(since.timestamp()), "i": "24h", "api_key": key},
        timeout=30,
    )
    r.raise_for_status()
    return [(datetime.fromtimestamp(p["t"], timezone.utc), p["v"]) for p in r.json() if p.get("v") is not None]


def read_csv(path: str):
    rows = []
    with open(os.path.expanduser(path), newline="") as fh:
        for row in csv.DictReader(fh):
            ts, val = list(row.values())[0], list(row.values())[1]
            if not val:
                continue
            rows.append((datetime.fromisoformat(ts.replace("Z", "+00:00")), float(val)))
    return rows


def plot(series, title, out_path: Path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6, 3), dpi=200)
    ax.plot([d for d, _ in series], [v for _, v in series], linewidth=1.2)
    ax.set_title(title, fontsize=9)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    print(f"saved {out_path} ({len(series)} points, last={series[-1][1]:,.4f} @ {series[-1][0]:%Y-%m-%d})")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=13, help="조회 기간(주). 원본 차트는 약 13주 구간")
    ap.add_argument("--out", default="reports/weekly/charts")
    ap.add_argument("--csv", action="append", default=[], metavar="NAME=PATH",
                    help="API 대신 CSV 사용. 예: --csv btc_price=~/Downloads/btc.csv")
    args = ap.parse_args()

    out = Path(args.out)
    since = datetime.now(timezone.utc) - timedelta(weeks=args.weeks)

    csv_map = dict(item.split("=", 1) for item in args.csv)
    if csv_map:
        for name, path in csv_map.items():
            title = SERIES.get(name, (name, "", ""))[0]
            plot(read_csv(path), title, out / f"{name}.png")
        return 0

    key = os.environ.get("GLASSNODE_API_KEY")
    if not key:
        print("GLASSNODE_API_KEY 가 없습니다. 환경변수를 설정하거나 --csv 모드를 사용하세요.", file=sys.stderr)
        return 1

    failed = []
    for name, (title, endpoint, asset) in SERIES.items():
        try:
            plot(fetch(endpoint, asset, since, key), title, out / f"{name}.png")
        except Exception as exc:  # 네트워크 차단·권한 없는 메트릭 등
            failed.append(f"{name}: {exc}")
    for line in failed:
        print(f"FAILED {line}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
