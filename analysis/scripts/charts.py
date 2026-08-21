#!/usr/bin/env python3
"""리포트용 차트 생성 (정적 PNG, Word 삽입용)."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CH = os.path.join(BASE, "charts")
os.makedirs(CH, exist_ok=True)

# 검증된 기본 팔레트 (light surface)
SURF = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#8a8880"
GRID = "#e6e5e1"
S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"   # blue / orange / aqua
POS, NEG, MID = "#2a78d6", "#e34948", "#f0efec"  # diverging blue↔red

plt.rcParams.update({
    "font.family": "WenQuanYi Zen Hei", "font.size": 10.5,
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.linewidth": 0.8,
    "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "grid.linestyle": "-",
    "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 200,
    "axes.unicode_minus": False,
})


def finish(ax, title, sub=None, ylab=None):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title(title, loc="left", fontsize=12.5, color=INK, pad=16 if sub else 8,
                 fontweight="bold")
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=9.5, color=INK2, va="bottom")
    if ylab:
        ax.set_ylabel(ylab, fontsize=9.5)


def save(fig, name):
    path = os.path.join(CH, name)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.28)
    plt.close(fig)
    print("saved", name)



def gapped(s: pd.Series, max_gap_days: int = 3) -> pd.Series:
    """관측 공백이 max_gap_days를 넘으면 선을 끊도록 NaN을 삽입."""
    s = s.dropna()
    idx, val = list(s.index), list(s.values)
    oi, ov = [], []
    for i, (t, v) in enumerate(zip(idx, val)):
        if i and (t - idx[i - 1]).days > max_gap_days:
            oi.append(idx[i - 1] + pd.Timedelta(days=1)); ov.append(np.nan)
        oi.append(t); ov.append(v)
    return pd.Series(ov, index=pd.DatetimeIndex(oi))


raw = pd.read_csv(os.path.join(BASE, "data", "panel.csv"), index_col=0, parse_dates=True)
res = json.load(open(os.path.join(BASE, "data", "results.json")))
clean = raw[~raw["flag_any"].astype(str).str.lower().isin(["true"])]
cb = clean["basis_consensus_bp"].dropna()

# ---------------------------------------------------------------- 1. 베이시스 시계열
fig, ax = plt.subplots(figsize=(9.2, 4.2))
band, LO, HI = 15, -95, 95
g = gapped(cb)
ax.axhspan(-band, band, color=GRID, alpha=0.8, zorder=0)
ax.axhline(0, color=MUTED, lw=0.9, zorder=1)
ax.plot(g.index, g.values, color=S1, lw=1.5, zorder=3)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:+.0f}"))
ax.set_ylim(LO, HI)
ax.set_yticks([-75, -50, -25, 0, 25, 50, 75])

# 실행 임계 밴드는 플롯 오른쪽 바깥에 직접 라벨
ax.annotate("±15bp\n비용 밴드", xy=(1.005, 0.5), xycoords="axes fraction",
            fontsize=9, color=INK2, va="center", ha="left", linespacing=1.4)

# 피드 이상치로 제외한 일자는 하단 러그로 표시 (값이 아니라 '제외 사실'만 전달)
flag = raw[raw["flag_any"].astype(str).str.lower() == "true"]["basis_consensus_bp"].dropna()
ax.scatter(flag.index, np.full(len(flag), LO + 5), marker="|", s=90,
           color=NEG, lw=1.1, zorder=4, clip_on=False)
ax.text(cb.index[2], LO + 11, "│ 하단 눈금 = 피드 이상치로 분석에서 제외한 일자",
        fontsize=8.5, color=NEG, va="bottom")
finish(ax, "그림 1. EURC ↔ USD 스테이블코인 아비트라지 베이시스",
       "일별, 베이시스(bp) = (EURC 내재 EURUSD / 법정 EURUSD - 1) × 10,000 · USD 레그는 정상 스테이블코인 7종 중앙값",
       "베이시스 (bp)")
save(fig, "fig1_basis_timeseries.png")

# ---------------------------------------------------------------- 2. 분포
fig, ax = plt.subplots(figsize=(7.6, 3.7))
ax.hist(cb.values, bins=42, color=S1, alpha=0.88, edgecolor=SURF, linewidth=0.8)
for q, lab in [(cb.quantile(.05), "p05"), (cb.median(), "중앙값"), (cb.quantile(.95), "p95")]:
    ax.axvline(q, color=INK2 if lab == "중앙값" else MUTED, lw=1.1)
    ax.text(q, ax.get_ylim()[1] * 0.94, f" {lab} {q:+.0f}", fontsize=9, color=INK2)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:+.0f}"))
ax.grid(axis="x", visible=False)
finish(ax, "그림 2. 베이시스 분포",
       f"정제 후 관측 {len(cb)}일 · 평균 {cb.mean():+.1f}bp · 표준편차 {cb.std():.1f}bp",
       "일수")
ax.set_xlabel("베이시스 (bp)", fontsize=9.5)
save(fig, "fig2_distribution.png")

# ---------------------------------------------------------------- 3. 레그 분해
fig, ax = plt.subplots(figsize=(9.2, 3.8))
e = clean["eurc_leg_bp"].dropna()
u = clean["usd_consensus_leg_bp"].dropna()
ax.axhline(0, color=MUTED, lw=0.9)
ge, gu = gapped(e), gapped(u)
ax.plot(ge.index, ge.values, color=S1, lw=1.5, label="EURC 레그 (EURC vs 법정 EUR)")
ax.plot(gu.index, gu.values, color=S2, lw=1.5, label="USD 레그 (USD 스테이블코인 중앙값 vs $1)")
ax.set_ylim(-72, 72)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:+.0f}"))
ax.legend(loc="upper left", fontsize=9.5, ncol=2, bbox_to_anchor=(0, 1.0))
finish(ax, "그림 3. 베이시스의 레그별 분해",
       f"베이시스 분산의 {res['decomposition']['share_eurc_leg_pct']:.0f}%가 EURC 레그에서 발생 · 두 레그 상관 {res['decomposition']['corr']:+.2f}",
       "페그 이탈 (bp)")
save(fig, "fig3_decomposition.png")

# ---------------------------------------------------------------- 4. USD 레그 단면
legs = res["usd_legs"]
order = sorted(legs, key=lambda k: legs[k]["mean"])
fig, ax = plt.subplots(figsize=(7.4, 3.9))
y = np.arange(len(order))
for i, k in enumerate(order):
    d = legs[k]
    ax.plot([d["p05"], d["p95"]], [i, i], color=S1, lw=2.4, alpha=0.32,
            solid_capstyle="round")
    ax.scatter([d["mean"]], [i], s=62, color=S1, zorder=3)
    ax.text(d["p95"] + 1.6, i, f"{d['mean']:+.1f}", va="center", fontsize=9.5, color=INK2)
ax.axvline(0, color=MUTED, lw=1.0)
ax.set_yticks(y); ax.set_yticklabels(order)
ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:+.0f}"))
finish(ax, "그림 4. USD 스테이블코인별 페그 이탈",
       "점 = 평균, 막대 = p05~p95 구간 · 자금 조달 레그로 어떤 코인을 쓰는지가 베이시스를 좌우",
       None)
ax.set_xlabel("$1 대비 이탈 (bp)", fontsize=9.5)
save(fig, "fig4_usd_legs.png")

# ---------------------------------------------------------------- 5. 임계치
th = res["thresholds"]
ks = [int(k) for k in th]
fig, ax = plt.subplots(figsize=(7.6, 3.6))
vals = [th[str(k)]["pct"] if str(k) in th else th[k]["pct"] for k in ks]
bars = ax.bar([str(k) for k in ks], vals, color=S1, width=0.62)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f"{v:.0f}%", ha="center",
            fontsize=9.5, color=INK2)
ax.grid(axis="x", visible=False)
ax.set_ylim(0, max(vals) * 1.18)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
finish(ax, "그림 7. 임계치별 기회 발생 빈도",
       "|베이시스|가 해당 임계치를 넘은 일자 비중 · 왕복 비용이 임계치보다 낮아야 실행 가능",
       "관측일 대비 비중")
ax.set_xlabel("임계치 (bp)", fontsize=9.5)
save(fig, "fig5_thresholds.png")

# ---------------------------------------------------------------- 6. 자기상관
ac = res["autocorr"]
lags = [1, 2, 3, 5, 10, 20]
fig, ax = plt.subplots(figsize=(6.6, 3.3))
vals = [ac[f"lag{k}"] for k in lags]
bars = ax.bar([str(k) for k in lags], vals, color=S1, width=0.55)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + (0.012 if v >= 0 else -0.03),
            f"{v:.2f}", ha="center", fontsize=9.5, color=INK2)
ax.axhline(0, color=MUTED, lw=0.9)
ax.grid(axis="x", visible=False)
finish(ax, "그림 6. 베이시스 자기상관",
       f"AR(1) {res['persistence']['ar1']:.2f} · 평균회귀 반감기 {res['persistence']['half_life_days']:.1f}일",
       "자기상관계수")
ax.set_xlabel("시차 (일)", fontsize=9.5)
save(fig, "fig6_autocorr.png")

# ---------------------------------------------------------------- 7. 월별
mon = res["monthly"]
mk = list(mon)
fig, ax = plt.subplots(figsize=(9.2, 3.6))
mv = [mon[k]["basis_mean"] for k in mk]
cols = [POS if v >= 0 else NEG for v in mv]
ax.bar(mk, mv, color=cols, width=0.6)
ax.axhline(0, color=MUTED, lw=0.9)
ax.grid(axis="x", visible=False)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:+.0f}"))
plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=9)
lo = int(np.argmin(mv))
ax.text(lo, mv[lo] + 1.6, f"{mv[lo]:+.0f}bp", ha="center", va="bottom",
        fontsize=9.5, color=SURF, fontweight="bold")
finish(ax, "그림 8. 월별 평균 베이시스",
       "파랑 = EURC 고평가(+), 빨강 = EURC 저평가(-) · 2026년 8월은 EURC 할인 확대 구간",
       "월평균 베이시스 (bp)")
save(fig, "fig7_monthly.png")

# ---------------------------------------------------------------- 8. 페어별
bp = res["basis_by_pair"]
po = sorted(bp, key=lambda k: bp[k]["mean"])
fig, ax = plt.subplots(figsize=(7.4, 3.9))
for i, k in enumerate(po):
    d = bp[k]
    ax.plot([d["p05"], d["p95"]], [i, i], color=S1, lw=2.4, alpha=0.32, solid_capstyle="round")
    ax.scatter([d["mean"]], [i], s=62, color=S1, zorder=3)
    ax.text(d["p95"] + 1.8, i, f"{d['mean']:+.1f}", va="center", fontsize=9.5, color=INK2)
ax.axvline(0, color=MUTED, lw=1.0)
ax.set_yticks(range(len(po)))
ax.set_yticklabels([f"EURC / {k}" for k in po])
ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:+.0f}"))
finish(ax, "그림 5. 페어 선택에 따른 베이시스 차이",
       f"점 = 평균, 막대 = p05~p95 · 같은 날 페어 간 스프레드 중앙값 {res['pair_spread_bp']['median']:.0f}bp",
       None)
ax.set_xlabel("베이시스 (bp)", fontsize=9.5)
save(fig, "fig8_pairs.png")
print("done")
