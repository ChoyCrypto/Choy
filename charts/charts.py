"""주보 3장(Weekly Tracker)에 들어가는 차트 정의.

각 함수는 (fig, 파일명) 을 돌려주며, build.py 가 out/ 에 저장한다.
차트 구성·단위·계열명은 2026.09.04 주보와 동일하게 맞췄다.
"""
from __future__ import annotations

import matplotlib.ticker as mticker
import pandas as pd

import style
from glassnode import MissingData, fetch

L = {  # 라벨 (한글 폰트가 없는 환경에서는 build.py 가 EN 으로 교체)
    "btc_price": "BTC 가격",
    "eth_price": "ETH 가격(우)",
    "btc_price_r": "BTC 가격(우)",
    "funding": "BTC 무기한 선물 펀딩비",
    "oi": "BTC 무기한 선물 미결제약정",
    "iv_1m": "BTC ATM 내재변동성(1개월)",
    "iv_3m": "BTC ATM 내재변동성(3개월)",
    "skew_1m": "BTC 25 Delta Skew(1개월)",
    "skew_6m": "BTC 25 Delta Skew(6개월)",
    "nasdaq": "BTC vs 나스닥",
    "gold": "BTC vs 금",
    "dxy": "BTC vs 달러인덱스",
    "usd": "(달러)",
    "pct": "(%)",
    "bn": "(십억 달러)",
    "mn": "(백만 달러)",
    "corr": "(상관계수)",
    "ratio": "(ETH/BTC)",
}

EN = {
    "btc_price": "BTC price", "eth_price": "ETH price (R)", "btc_price_r": "BTC price (R)",
    "funding": "BTC perp funding rate", "oi": "BTC perp open interest",
    "iv_1m": "BTC ATM IV (1M)", "iv_3m": "BTC ATM IV (3M)",
    "skew_1m": "BTC 25d skew (1M)", "skew_6m": "BTC 25d skew (6M)",
    "nasdaq": "BTC vs Nasdaq", "gold": "BTC vs Gold", "dxy": "BTC vs DXY",
    "usd": "(USD)", "pct": "(%)", "bn": "(USD bn)", "mn": "(USD mn)",
    "corr": "(corr)", "ratio": "(ETH/BTC)",
}


def _s(df: pd.DataFrame) -> pd.Series:
    """단일 계열 DataFrame 을 Series 로."""
    return df.iloc[:, 0]


# --- P.5 가격 -------------------------------------------------------------
def btc_eth_price(since, until):
    btc = _s(fetch("btc_price", since, until))
    eth = _s(fetch("eth_price", since, until))
    fig, ax, ax2 = style.new_axes(twin=True)
    ax.plot(btc.index, btc.values, color=style.NAVY, label=L["btc_price"])
    ax2.plot(eth.index, eth.values, color=style.ORANGE, label=L["eth_price"])
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax2.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    style.finish(fig, ax, ax2, unit_left=L["usd"], unit_right=L["usd"])
    return fig, "p5_btc_eth_price"


# --- P.5 ETF 자금 흐름 (Bloomberg CSV) ------------------------------------
def _etf_bar(key, name):
    def build(since, until):
        s = _s(fetch(key, since, until))
        fig, ax, _ = style.new_axes()
        colors = [style.NAVY if v >= 0 else style.ORANGE for v in s.values]
        ax.bar(s.index, s.values, color=colors, width=1.0)
        ax.axhline(0, color=style.AXIS_GRAY, linewidth=0.6)
        style.finish(fig, ax, unit_left=L["mn"])
        return fig, name

    build.__name__ = name
    return build


etf_btc_spot = _etf_bar("etf_btc_spot_flow", "p5_etf_btc_spot_flow")
etf_eth_spot = _etf_bar("etf_eth_spot_flow", "p5_etf_eth_spot_flow")
etf_btc_futures = _etf_bar("etf_btc_futures_flow", "p5_etf_btc_futures_flow")


# --- P.6 파생시장 ---------------------------------------------------------
def btc_funding_vs_price(since, until):
    funding = _s(fetch("btc_funding", since, until)) * 100  # 비율 -> %
    price = _s(fetch("btc_price", since, until))
    fig, ax, ax2 = style.new_axes(twin=True)
    ax.plot(funding.index, funding.values, color=style.NAVY, label=L["funding"])
    ax.axhline(0, color=style.AXIS_GRAY, linewidth=0.5)
    ax2.plot(price.index, price.values, color=style.ORANGE, label=L["btc_price_r"])
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:.4f}%"))
    ax2.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    style.finish(fig, ax, ax2, unit_left=L["pct"], unit_right=L["usd"])
    return fig, "p6_btc_funding_rate"


def btc_oi_vs_price(since, until):
    oi = _s(fetch("btc_oi", since, until)) / 1e9  # 달러 -> 십억 달러
    price = _s(fetch("btc_price", since, until))
    fig, ax, ax2 = style.new_axes(twin=True)
    ax.plot(oi.index, oi.values, color=style.NAVY, label=L["oi"])
    ax2.plot(price.index, price.values, color=style.ORANGE, label=L["btc_price_r"])
    ax2.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    style.finish(fig, ax, ax2, unit_left=L["bn"], unit_right=L["usd"])
    return fig, "p6_btc_open_interest"


def btc_atm_iv(since, until):
    iv1 = _s(fetch("btc_iv_1m", since, until))
    iv3 = _s(fetch("btc_iv_3m", since, until))
    fig, ax, _ = style.new_axes()
    ax.plot(iv1.index, iv1.values, color=style.NAVY, label=L["iv_1m"])
    ax.plot(iv3.index, iv3.values, color=style.ORANGE, label=L["iv_3m"])
    style.finish(fig, ax, unit_left=L["pct"])
    return fig, "p6_btc_atm_iv"


def btc_skew(since, until):
    s1 = _s(fetch("btc_skew_1m", since, until))
    s6 = _s(fetch("btc_skew_6m", since, until))
    fig, ax, _ = style.new_axes()
    ax.plot(s1.index, s1.values, color=style.NAVY, label=L["skew_1m"])
    ax.plot(s6.index, s6.values, color=style.ORANGE, label=L["skew_6m"])
    ax.axhline(0, color=style.AXIS_GRAY, linewidth=0.5)
    style.finish(fig, ax, unit_left=L["pct"])
    return fig, "p6_btc_25delta_skew"


# --- P.7 도미넌스 및 알트코인 --------------------------------------------
def btc_dominance(since, until):
    dom = _s(fetch("btc_dominance", since, until))
    if dom.max() <= 1.5:      # 비율로 오면 % 로 변환
        dom = dom * 100
    fig, ax, _ = style.new_axes()
    ax.plot(dom.index, dom.values, color=style.NAVY)
    style.finish(fig, ax, unit_left=L["pct"])
    return fig, "p7_btc_dominance"


def eth_btc_ratio(since, until):
    btc = _s(fetch("btc_price", since, until))
    eth = _s(fetch("eth_price", since, until))
    ratio = (eth / btc).dropna()
    fig, ax, _ = style.new_axes()
    ax.plot(ratio.index, ratio.values, color=style.NAVY)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:.3f}"))
    style.finish(fig, ax, unit_left=L["ratio"])
    return fig, "p7_eth_btc_ratio"


def altcoin_mcap(since, until):
    s = _s(fetch("altcoin_mcap", since, until))
    if s.max() > 1e6:          # 달러로 오면 십억 달러로 변환
        s = s / 1e9
    fig, ax, _ = style.new_axes()
    ax.plot(s.index, s.values, color=style.NAVY)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    style.finish(fig, ax, unit_left=L["bn"])
    return fig, "p7_altcoin_marketcap"


def btc_correlation(since, until):
    df = fetch("btc_correlation", since, until)
    fig, ax, _ = style.new_axes()
    corr_labels = [L["nasdaq"], L["gold"], L["dxy"]]
    for col, color, lab in zip(df.columns, style.SERIES_COLORS, corr_labels):
        ax.plot(df.index, df[col].values, color=color, label=lab)
    ax.axhline(0, color=style.AXIS_GRAY, linewidth=0.5)
    style.finish(fig, ax, unit_left=L["corr"])
    return fig, "p7_btc_correlation"


# --- P.4 스테이블코인 점유율 (DefiLlama CSV) ------------------------------
def stablecoin_share(since, until):
    df = fetch("stablecoin_share", since, until)
    fig, ax, _ = style.new_axes()
    ax.stackplot(df.index, *[df[c].values for c in df.columns],
                 labels=list(df.columns),
                 colors=style.AREA_COLORS[:len(df.columns)])
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:.0f}%"))
    style.finish(fig, ax, unit_left=L["pct"], tick_days=30)
    return fig, "p4_stablecoin_share"


ALL = [
    btc_eth_price, etf_btc_spot, etf_eth_spot, etf_btc_futures,
    btc_funding_vs_price, btc_oi_vs_price, btc_atm_iv, btc_skew,
    btc_dominance, eth_btc_ratio, altcoin_mcap, btc_correlation,
    stablecoin_share,
]
