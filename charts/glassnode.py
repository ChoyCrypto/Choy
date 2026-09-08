"""Glassnode API + CSV 데이터 로더.

우선순위:
  1) data/<key>.csv 가 있으면 그것을 사용 (Glassnode 웹에서 내려받은 CSV,
     또는 Bloomberg/TradingView 등 Glassnode 밖 데이터)
  2) GLASSNODE_API_KEY 가 있으면 API 호출 후 data/<key>.csv 로 캐시

CSV 포맷은 Glassnode 웹 다운로드와 동일하게 첫 열이 날짜, 나머지가 값이다.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import requests

import certs

certs.setup()

API = "https://api.glassnode.com/v1/metrics"
DATA_DIR = Path(__file__).parent / "data"

# 차트 키 -> Glassnode 엔드포인트/파라미터
ENDPOINTS = {
    "btc_price":        ("market/price_usd_close", {"a": "BTC"}),
    "eth_price":        ("market/price_usd_close", {"a": "ETH"}),
    "btc_funding":      ("derivatives/futures_funding_rate_perpetual_all", {"a": "BTC"}),
    "btc_oi":           ("derivatives/futures_open_interest_perpetual_sum_all", {"a": "BTC"}),
    "btc_iv_1m":        ("derivatives/options_atm_implied_volatility_1_month", {"a": "BTC"}),
    "btc_iv_3m":        ("derivatives/options_atm_implied_volatility_3_months", {"a": "BTC"}),
    "btc_skew_1m":      ("derivatives/options_25delta_skew_1_month", {"a": "BTC"}),
    "btc_skew_6m":      ("derivatives/options_25delta_skew_6_months", {"a": "BTC"}),
    "btc_dominance":    ("market/marketcap_dominance", {"a": "BTC"}),
}

# Glassnode 로 받을 수 없어 CSV 로만 채우는 계열 (주보 각주의 출처와 동일)
CSV_ONLY = {
    "etf_btc_spot_flow":  "Bloomberg: 미국 BTC 현물 ETF 일별 자금 유출입 (백만 달러)",
    "etf_eth_spot_flow":  "Bloomberg: 미국 ETH 현물 ETF 일별 자금 유출입 (백만 달러)",
    "etf_btc_futures_flow": "Bloomberg: 미국 BTC 선물 ETF 일별 자금 유출입 (백만 달러)",
    "altcoin_mcap":       "TradingView TOTAL2: 알트코인 시가총액 (십억 달러)",
    "btc_correlation":    "Bloomberg: BTC 30일 상관계수 (나스닥/금/달러인덱스)",
    "stablecoin_share":   "DefiLlama: 스테이블코인 시가총액 점유율 (%)",
}


class MissingData(Exception):
    pass


def _csv_path(key: str) -> Path:
    return DATA_DIR / f"{key}.csv"


def _read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col], utc=True).dt.tz_localize(None)
    return df.set_index(date_col).sort_index()


def fetch(key: str, since=None, until=None, *, refresh: bool = False) -> pd.DataFrame:
    """계열 하나를 DataFrame(날짜 인덱스)으로 반환."""
    path = _csv_path(key)
    if path.exists() and not refresh:
        return _slice(_read_csv(path), since, until)

    if key in CSV_ONLY:
        raise MissingData(
            f"'{key}' 는 Glassnode API 로 받을 수 없습니다. "
            f"{CSV_ONLY[key]} 를 {path} 로 저장해 주세요."
        )
    if key not in ENDPOINTS:
        raise MissingData(f"알 수 없는 계열: {key}")

    api_key = os.environ.get("GLASSNODE_API_KEY")
    if not api_key:
        raise MissingData(
            f"'{key}' 를 받으려면 GLASSNODE_API_KEY 환경변수를 설정하거나 "
            f"{path} 에 CSV 를 넣어 주세요."
        )

    endpoint, params = ENDPOINTS[key]
    # 주기(i)와 통화(c)는 기본값을 두되 ENDPOINTS 쪽 설정이 우선한다
    query = {"i": "24h", **params, "api_key": api_key}
    resp = requests.get(f"{API}/{endpoint}", params=query, timeout=30)
    resp.raise_for_status()
    rows = resp.json()
    if not rows:
        raise MissingData(f"'{key}' 응답이 비어 있습니다 (플랜 권한을 확인하세요).")

    if "v" in rows[0]:
        df = pd.DataFrame({"t": [r["t"] for r in rows], key: [r["v"] for r in rows]})
        df = df.set_index("t")
    else:  # {"t":..., "o": {...}} 형태 (다계열)
        df = pd.DataFrame([{"t": r["t"], **r["o"]} for r in rows]).set_index("t")
    df.index = pd.to_datetime(df.index, unit="s")
    df.index.name = "date"

    DATA_DIR.mkdir(exist_ok=True)
    df.to_csv(path)
    return _slice(df, since, until)


def _slice(df: pd.DataFrame, since, until) -> pd.DataFrame:
    if since is not None:
        df = df[df.index >= pd.Timestamp(since)]
    if until is not None:
        df = df[df.index <= pd.Timestamp(until)]
    return df
