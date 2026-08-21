#!/usr/bin/env python3
"""
달러화 스테이블코인 ↔ 비달러화 스테이블코인(EURC) 아비트라지 분석 (v2, 데이터 정제 포함).

베이시스 정의
-------------
수집 파일은 USD 기준 환율(usd[x] = 1 USD 당 x 단위)이므로
자산 x 1단위의 USD 가격은 P(x) = 1 / usd[x] 이다.

  EURC 레그(bp) = (P(EURC) / P(EUR) - 1) x 10,000    비-USD 스테이블코인의 페그 이탈
  USD 레그(bp)  = (P(S)    / 1.0      - 1) x 10,000  USD 스테이블코인의 페그 이탈
  베이시스(bp)  = (P(EURC) / P(S) / P(EUR) - 1) x 10,000  ≈  EURC 레그 - USD 레그

베이시스 < 0 : EURC가 법정 유로 대비 저평가.
  → S로 EURC 매수 → Circle에서 EURC를 EUR로 1:1 상환 → EUR을 USD로 매도 → S 재매수
베이시스 > 0 : 반대 방향(EUR을 EURC로 발행해 매도).

데이터 정제
-----------
원천 피드(@fawazahmed0/currency-api)는 일 1회 스냅샷 집계값이며 세 가지 결함을 확인했다.
  (1) FRAX 티커 불연속 — 2025년 2~3분기 +100~+277% 이탈. 토큰 재구성(frxUSD 전환)으로
      동일 티커가 다른 자산을 가리킨 구간. 전면 제외.
  (2) USDC 시리즈 오염 — 2025-06~10월 USDC가 $1.009~$1.014로 표시(+90~136bp).
      같은 날 USDT/DAI는 $1.000 근처. 단일 시리즈 오류로 판단.
  (3) EURC 소스 전환 아티팩트 — 2026-07-31~08-10 EURC가 1.1219와 1.1492 두 레벨을
      격일로 오감(약 2.4% 오프셋). 동일 기간 EURC 유통량은 사상 최고치로 시장 스트레스
      정황이 없어 피드 결함으로 판단. 2025-07-04/05, 2026-06-19/24/25도 동일 유형.

→ 대응: (a) FRAX·BUSD·FEI 제외, (b) 단일 시리즈 의존 대신 정상 USD 스테이블코인의
   **중앙값(consensus)** 을 USD 레그로 사용, (c) MAD 기반 로버스트 이상치 플래그.
"""
import json, glob, os, sys
import numpy as np
import pandas as pd

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(BASE, "data", "raw")
OUTD = os.path.join(BASE, "data")

# 분석에 사용하는 USD 스테이블코인 (FRAX/BUSD/FEI는 아래 사유로 제외)
CORE_USD = ["usdt", "usdc", "dai", "usdp", "usdd", "gusd", "tusd"]
EXCLUDED = {
    "frax": "티커 불연속 — 2025년 2~3분기 +100~+277% 이탈(frxUSD 재구성으로 티커가 다른 자산 지시)",
    "busd": "발행 중단(2023년 페이서 중단) — 잔존 유동성 희박, +815bp 단일 이상치 관측",
    "fei":  "프로토콜 청산(2022년) — 유효 시세 부재",
}
ANALYSIS_START = "2025-05-30"     # EURC 관측이 연속적으로 존재하는 시작일
OUTLIER_MAD = 6.0                 # 로버스트 z-score 임계
OUTLIER_ABS_BP = 100.0            # 절대 임계(bp)


# ----------------------------------------------------------------------------- 로딩
def load_panel() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        d = json.load(open(f))
        r = dict(d["usd"])
        r["date"] = os.path.basename(f)[:-5]
        rows.append(r)
    df = pd.DataFrame(rows).set_index("date").sort_index()
    df.index = pd.to_datetime(df.index)
    return df


def desc(x: pd.Series) -> dict:
    x = pd.Series(x).dropna()
    if x.empty:
        return {"n": 0}
    return {"n": int(len(x)), "mean": float(x.mean()), "median": float(x.median()),
            "sd": float(x.std()), "min": float(x.min()), "max": float(x.max()),
            "p05": float(x.quantile(.05)), "p25": float(x.quantile(.25)),
            "p75": float(x.quantile(.75)), "p95": float(x.quantile(.95)),
            "mean_abs": float(x.abs().mean()), "p95_abs": float(x.abs().quantile(.95)),
            "pct_neg": float((x < 0).mean() * 100)}


def robust_flags(s: pd.Series) -> pd.Series:
    """MAD 기반 로버스트 z-score 또는 절대 임계 초과 시 True."""
    x = s.dropna()
    med = x.median()
    mad = (x - med).abs().median()
    scale = 1.4826 * mad if mad > 0 else x.std()
    z = (s - med).abs() / scale
    return (z > OUTLIER_MAD) | (s.abs() > OUTLIER_ABS_BP)


def half_life(series: pd.Series) -> float:
    s = series.dropna()
    y = s.diff().dropna()
    x = s.shift(1).reindex(y.index)
    ok = x.notna() & y.notna()
    if ok.sum() < 30:
        return float("nan")
    x_, y_ = x[ok].to_numpy(), y[ok].to_numpy()
    X = np.column_stack([np.ones_like(x_), x_])
    beta = np.linalg.lstsq(X, y_, rcond=None)[0][1]
    if beta >= 0:
        return float("inf")
    return float(np.log(2) / -np.log(1 + beta))


# ----------------------------------------------------------------------------- 메인
def main() -> int:
    df = load_panel()
    res: dict = {}

    res["source"] = {
        "dataset": "@fawazahmed0/currency-api (npm, 일별 버전 스냅샷)",
        "retrieved": str(df.index.max().date()),
        "full_start": str(df.index.min().date()), "full_end": str(df.index.max().date()),
        "full_days": int(len(df)),
        "eurc_first_obs": str(df["eurc"].first_valid_index().date()),
        "eurc_obs_total": int(df["eurc"].notna().sum()),
    }

    win = df.loc[ANALYSIS_START:].copy()
    cols = ["eur", "eurc"] + [c for c in CORE_USD if c in win.columns]
    price = (1.0 / win[cols])
    price.columns = [c.upper() for c in cols]

    out = pd.DataFrame(index=win.index)
    out["eurusd_spot"] = price["EUR"]
    out["eurc_usd"] = price["EURC"]
    out["eurc_leg_bp"] = (price["EURC"] / price["EUR"] - 1.0) * 1e4

    for s in CORE_USD:
        S = s.upper()
        out[f"{S}_usd"] = price[S]
        out[f"{S}_leg_bp"] = (price[S] - 1.0) * 1e4

    # --- USD 레그 컨센서스: 정상 USD 스테이블코인 가격의 중앙값 -------------------
    usd_px = price[[s.upper() for s in CORE_USD]]
    out["usd_consensus_usd"] = usd_px.median(axis=1)
    out["usd_consensus_leg_bp"] = (out["usd_consensus_usd"] - 1.0) * 1e4
    out["usd_dispersion_bp"] = (usd_px.max(axis=1) - usd_px.min(axis=1)) * 1e4

    # --- 베이시스 -----------------------------------------------------------------
    basis = {}
    for s in CORE_USD:
        S = s.upper()
        basis[S] = ((price["EURC"] / price[S]) / price["EUR"] - 1.0) * 1e4
        out[f"basis_EURC_{S}_bp"] = basis[S]
    basis_df = pd.DataFrame(basis)

    out["basis_consensus_bp"] = ((price["EURC"] / out["usd_consensus_usd"])
                                 / price["EUR"] - 1.0) * 1e4

    # --- 이상치 플래그 -------------------------------------------------------------
    out["flag_eurc"] = robust_flags(out["eurc_leg_bp"])
    out["flag_usdc_feed"] = out["USDC_leg_bp"].abs() > 50      # 2025년 USDC 오염 구간
    out["flag_any"] = out["flag_eurc"] | out["flag_usdc_feed"]

    clean = out[~out["flag_any"].fillna(False)].copy()
    out["eurusd_ret"] = np.log(out["eurusd_spot"]).diff()
    clean["eurusd_ret"] = np.log(clean["eurusd_spot"]).diff()

    out.to_csv(os.path.join(OUTD, "panel.csv"), float_format="%.8f")
    clean.to_csv(os.path.join(OUTD, "panel_clean.csv"), float_format="%.8f")

    have = out["eurc_usd"].notna()
    res["window"] = {
        "start": str(out.index.min().date()), "end": str(out.index.max().date()),
        "calendar_days": int((out.index.max() - out.index.min()).days) + 1,
        "obs_with_eurc": int(have.sum()),
        "coverage_pct": round(float(have.mean() * 100), 1),
        "flagged_eurc": int(out.loc[have, "flag_eurc"].sum()),
        "flagged_usdc_feed": int(out.loc[have, "flag_usdc_feed"].sum()),
        "flagged_any": int(out.loc[have, "flag_any"].sum()),
        "clean_obs": int(clean["eurc_usd"].notna().sum()),
    }
    res["excluded_series"] = EXCLUDED
    res["flagged_dates"] = [
        {"date": str(i.date()), "eurc_leg_bp": round(float(r["eurc_leg_bp"]), 1),
         "usdc_leg_bp": round(float(r["USDC_leg_bp"]), 1),
         "reason": "EURC 소스 이상" if r["flag_eurc"] else "USDC 피드 오염"}
        for i, r in out[out["flag_any"].fillna(False) & have].iterrows()
    ]

    # --- 통계 -----------------------------------------------------------------------
    cb = clean["basis_consensus_bp"].dropna()
    res["basis_consensus"] = desc(cb)
    res["basis_consensus_raw"] = desc(out["basis_consensus_bp"])
    res["eurc_leg"] = desc(clean["eurc_leg_bp"])
    res["usd_consensus_leg"] = desc(clean["usd_consensus_leg_bp"])
    res["usd_dispersion"] = desc(clean["usd_dispersion_bp"])
    res["basis_by_pair"] = {S: desc(clean[f"basis_EURC_{S}_bp"]) for S in basis_df.columns}
    res["usd_legs"] = {S: desc(clean[f"{S}_leg_bp"]) for S in basis_df.columns}

    # 지속성
    res["persistence"] = {"ar1": float(cb.autocorr(lag=1)), "half_life_days": half_life(cb)}
    res["autocorr"] = {f"lag{k}": float(cb.autocorr(lag=k)) for k in [1, 2, 3, 5, 10, 20]}

    # 분해
    j = clean[["eurc_leg_bp", "usd_consensus_leg_bp"]].dropna()
    ve, vu = float(j["eurc_leg_bp"].var()), float(j["usd_consensus_leg_bp"].var())
    cov = float(j["eurc_leg_bp"].cov(j["usd_consensus_leg_bp"]))
    vb = ve + vu - 2 * cov
    res["decomposition"] = {"var_eurc_leg": ve, "var_usd_leg": vu, "cov": cov,
                            "var_basis": vb, "share_eurc_leg_pct": ve / vb * 100,
                            "share_usd_leg_pct": vu / vb * 100,
                            "corr": float(j["eurc_leg_bp"].corr(j["usd_consensus_leg_bp"]))}

    # 타이밍 진단(스냅샷 시각 불일치 여부)
    dd = pd.DataFrame({"db": cb.diff(), "r": clean["eurusd_ret"]}).dropna()
    res["timing_diagnostic"] = {
        "n": int(len(dd)),
        "corr_dbasis_vs_eurusd_ret": float(dd["db"].corr(dd["r"])),
        "beta_bp_per_1pct_move": float(np.polyfit(dd["r"], dd["db"], 1)[0] / 100.0),
    }

    # 임계치별 기회 빈도
    res["thresholds"] = {}
    for t in [5, 10, 15, 20, 25, 30, 40, 50, 75]:
        hit = cb.abs() > t
        res["thresholds"][t] = {
            "days": int(hit.sum()), "pct": round(float(hit.mean() * 100), 1),
            "mean_abs_when_hit": float(cb[hit].abs().mean()) if hit.any() else 0.0,
            "mean_excess_over_t": float((cb[hit].abs() - t).mean()) if hit.any() else 0.0,
        }

    # 변동성 레짐
    vol = clean["eurusd_ret"].rolling(21).std() * np.sqrt(252) * 100
    reg = pd.DataFrame({"basis": cb, "vol": vol}).dropna()
    q1, q2 = reg["vol"].quantile([1/3, 2/3])
    reg["regime"] = np.where(reg["vol"] <= q1, "저변동", np.where(reg["vol"] <= q2, "중변동", "고변동"))
    res["vol_regime"] = {r: {"n": int(len(g)), "vol_mean": float(g["vol"].mean()),
                             "basis_mean": float(g["basis"].mean()),
                             "basis_mean_abs": float(g["basis"].abs().mean()),
                             "basis_sd": float(g["basis"].std())}
                         for r, g in reg.groupby("regime")}

    # 월별
    mon = pd.DataFrame({"basis": cb, "eurc_leg": clean["eurc_leg_bp"],
                        "usd_leg": clean["usd_consensus_leg_bp"],
                        "eurusd": clean["eurusd_spot"]}).dropna()
    mg = mon.groupby(mon.index.to_period("M")).agg(
        n=("basis", "size"), basis_mean=("basis", "mean"), basis_sd=("basis", "std"),
        basis_min=("basis", "min"), basis_max=("basis", "max"),
        abs_mean=("basis", lambda x: x.abs().mean()),
        eurc_leg=("eurc_leg", "mean"), usd_leg=("usd_leg", "mean"),
        eurusd=("eurusd", "mean"))
    res["monthly"] = {str(k): {c: (None if pd.isna(v) else float(v)) for c, v in r.items()}
                      for k, r in mg.iterrows()}

    # 백테스트
    def backtest(series: pd.Series, entry_bp: float, cost_bp: float, max_hold: int = 10):
        s = series.dropna()
        v, idx = s.to_numpy(), s.index
        trades, i = [], 0
        while i < len(v):
            if abs(v[i]) > entry_bp:
                entry, j, exit_v, held = v[i], i + 1, v[i], 0
                while j < len(v) and j - i <= max_hold:
                    held, exit_v = j - i, v[j]
                    if np.sign(v[j]) != np.sign(entry) or abs(v[j]) < 5:
                        break
                    j += 1
                gross = ((abs(entry) - abs(exit_v)) if np.sign(exit_v) == np.sign(entry)
                         else (abs(entry) + abs(exit_v)))
                trades.append({"entry_date": str(idx[i].date()), "entry_bp": float(entry),
                               "exit_bp": float(exit_v), "hold_days": int(held),
                               "gross_bp": float(gross), "net_bp": float(gross - cost_bp)})
                i = j + 1
            else:
                i += 1
        if not trades:
            return {"n_trades": 0, "gross_mean_bp": 0.0, "net_mean_bp": 0.0,
                    "net_total_bp": 0.0, "hit_rate_pct": 0.0, "avg_hold_days": 0.0,
                    "best_bp": 0.0, "worst_bp": 0.0}
        t = pd.DataFrame(trades)
        return {"n_trades": int(len(t)), "gross_mean_bp": float(t["gross_bp"].mean()),
                "net_mean_bp": float(t["net_bp"].mean()),
                "net_total_bp": float(t["net_bp"].sum()),
                "hit_rate_pct": float((t["net_bp"] > 0).mean() * 100),
                "avg_hold_days": float(t["hold_days"].mean()),
                "best_bp": float(t["net_bp"].max()), "worst_bp": float(t["net_bp"].min())}

    res["backtest"] = {f"entry{e}_cost{c}": backtest(cb, e, c)
                       for e, c in [(15, 10), (20, 10), (20, 15), (25, 15),
                                    (30, 15), (30, 25), (40, 25), (50, 25)]}

    # 페어 간 스프레드 / 상관
    bclean = clean[[f"basis_EURC_{S}_bp" for S in basis_df.columns]].dropna(how="all")
    bclean.columns = list(basis_df.columns)
    res["pair_spread_bp"] = desc(bclean.max(axis=1) - bclean.min(axis=1))
    res["pair_correlation"] = bclean.corr().round(3).to_dict()

    with open(os.path.join(OUTD, "results.json"), "w") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False, default=float)

    # ------------------------------------------------------------------ 콘솔 요약
    p = lambda t: print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)
    p("데이터 커버리지 / 정제")
    print(json.dumps(res["window"], indent=2, ensure_ascii=False))
    print(f"플래그된 일자 {len(res['flagged_dates'])}건")
    p("정제 후 핵심 지표 (bp)")
    print(pd.DataFrame({"컨센서스 베이시스": res["basis_consensus"],
                        "EURC 레그": res["eurc_leg"],
                        "USD 레그": res["usd_consensus_leg"],
                        "USD 분산도": res["usd_dispersion"]}).T.round(2).to_string())
    p("페어별 베이시스 (정제 후, bp)")
    print(pd.DataFrame(res["basis_by_pair"]).T[
        ["n", "mean", "median", "sd", "p05", "p95", "mean_abs", "pct_neg"]].round(2).to_string())
    p("USD 스테이블코인 레그 (정제 후, bp)")
    print(pd.DataFrame(res["usd_legs"]).T[
        ["n", "mean", "median", "sd", "min", "max", "mean_abs"]].round(2).to_string())
    p("지속성 / 분해 / 타이밍")
    print(json.dumps({k: res[k] for k in
                      ["persistence", "autocorr", "decomposition", "timing_diagnostic"]},
                     indent=2, ensure_ascii=False))
    p("임계치별 기회 빈도")
    print(pd.DataFrame(res["thresholds"]).T.round(2).to_string())
    p("백테스트")
    print(pd.DataFrame(res["backtest"]).T.round(2).to_string())
    p("월별")
    print(mg.round(2).to_string())
    p("변동성 레짐")
    print(pd.DataFrame(res["vol_regime"]).T.round(2).to_string())
    p("페어 간 스프레드")
    print(json.dumps(res["pair_spread_bp"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
