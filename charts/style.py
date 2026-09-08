"""주보(디지털자산 Weekly) 차트 공통 스타일.

한화투자증권 리서치센터 주보에 실리는 차트 포맷을 재현한다.
- 흰 배경, 위/오른쪽 축선 제거
- 단위는 y축 상단에 (달러), (%) 형태로 표기
- x축은 MM/DD, 14일 간격
- 범례는 상단 가로 배치, 테두리 없음
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 주보 본문 차트 색상 (좌축 네이비 / 우축 오렌지 / 보조 그레이)
NAVY = "#003c71"
ORANGE = "#f7941e"
GRAY = "#9b9b9b"
RED = "#c8102e"
GREEN = "#00843d"
SERIES_COLORS = [NAVY, ORANGE, GRAY, RED, GREEN, "#6f42c1"]

# 스테이블코인 점유율 등 영역 차트용
AREA_COLORS = [NAVY, ORANGE, GRAY, "#c8102e", "#00843d", "#d9d9d9"]

AXIS_GRAY = "#595959"
FIG_SIZE = (4.6, 2.6)   # 슬라이드 2단 배치 기준
DPI = 300

_KOREAN_CANDIDATES = [
    "Malgun Gothic",      # Windows
    "AppleGothic",        # macOS
    "Apple SD Gothic Neo",
    "NanumGothic",
    "Noto Sans KR",
    "Noto Sans CJK KR",
]


def korean_font() -> str | None:
    """설치된 한글 폰트 이름을 반환. 없으면 None."""
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in _KOREAN_CANDIDATES:
        if name in available:
            return name
    return None


def apply_style() -> bool:
    """전역 rcParams 적용. 한글 폰트를 찾았으면 True."""
    font = korean_font()
    if font:
        plt.rcParams["font.family"] = font
    plt.rcParams.update({
        "axes.unicode_minus": False,
        "figure.dpi": DPI,
        "savefig.dpi": DPI,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": AXIS_GRAY,
        "axes.linewidth": 0.6,
        "font.size": 7,
        "axes.labelsize": 7,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "xtick.color": AXIS_GRAY,
        "ytick.color": AXIS_GRAY,
        "text.color": AXIS_GRAY,
        "axes.labelcolor": AXIS_GRAY,
        "lines.linewidth": 1.0,
        "legend.frameon": False,
    })
    return font is not None


def new_axes(twin: bool = False):
    """차트 1개용 figure/axes 생성. twin=True면 우측 축을 함께 반환."""
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    ax2 = ax.twinx() if twin else None
    return fig, ax, ax2


def finish(fig, ax, ax2=None, *, unit_left="", unit_right="", legend=True,
           tick_days=14):
    """축·단위·범례·여백을 주보 포맷으로 정리.

    범례는 plot(label=...) 로 붙인 계열만 모은다. 기준선(axhline)처럼
    label 을 주지 않은 아티스트는 자동으로 제외된다.
    """
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(ax2 is not None and spine == "right")
    ax.spines["left"].set_color(AXIS_GRAY)
    ax.spines["bottom"].set_color(AXIS_GRAY)
    if ax2 is not None:
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_color(AXIS_GRAY)
        ax2.spines["left"].set_visible(False)

    ax.xaxis.set_major_locator(mdates.DayLocator(interval=tick_days))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
    ax.tick_params(axis="both", length=2, width=0.6)
    if ax2 is not None:
        ax2.tick_params(axis="y", length=2, width=0.6)

    # 단위는 축 상단 바깥에 표기 (주보 포맷)
    if unit_left:
        ax.annotate(unit_left, xy=(0, 1), xycoords="axes fraction",
                    xytext=(-2, 4), textcoords="offset points",
                    ha="right", va="bottom", fontsize=7, color=AXIS_GRAY)
    if unit_right and ax2 is not None:
        ax2.annotate(unit_right, xy=(1, 1), xycoords="axes fraction",
                     xytext=(2, 4), textcoords="offset points",
                     ha="left", va="bottom", fontsize=7, color=AXIS_GRAY)

    if legend:
        handles, labels = ax.get_legend_handles_labels()
        if ax2 is not None:
            h2, l2 = ax2.get_legend_handles_labels()
            handles, labels = handles + h2, labels + l2
        if handles:
            ax.legend(handles, labels, loc="upper center",
                      bbox_to_anchor=(0.5, 1.16), ncol=min(len(labels), 3),
                      handlelength=1.4, columnspacing=1.2)

    fig.tight_layout(pad=0.4)
    return fig


def save(fig, path):
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
