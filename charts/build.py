#!/usr/bin/env python3
"""주보 차트 일괄 생성.

  export GLASSNODE_API_KEY=...
  python build.py --date 2026-09-04

--date 는 주보 공표일. 차트 구간은 그 날짜 기준 직전 3개월(주보와 동일)이다.
데이터가 없는 계열은 건너뛰고 무엇이 없는지 마지막에 알려준다.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

import charts
import style
from glassnode import MissingData

OUT = Path(__file__).parent / "out"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True, help="주보 공표일 (YYYY-MM-DD)")
    p.add_argument("--months", type=int, default=3, help="차트 구간 개월 수")
    p.add_argument("--lang", choices=["ko", "en"], default="ko")
    p.add_argument("--only", nargs="*", help="특정 차트 함수명만 생성")
    args = p.parse_args()

    has_korean = style.apply_style()
    if args.lang == "en" or not has_korean:
        if args.lang == "ko" and not has_korean:
            print("! 한글 폰트를 찾지 못해 영문 라벨로 생성합니다 "
                  "(맑은 고딕/AppleGothic/나눔고딕 설치 시 한글로 나옵니다).")
        charts.L.update(charts.EN)

    until = pd.Timestamp(args.date)
    since = until - pd.DateOffset(months=args.months)

    OUT.mkdir(exist_ok=True)
    made, missing = [], []
    for fn in charts.ALL:
        if args.only and fn.__name__ not in args.only:
            continue
        try:
            fig, name = fn(since, until)
        except MissingData as e:
            missing.append(f"  - {fn.__name__}: {e}")
            continue
        path = OUT / f"{name}.png"
        style.save(fig, path)
        made.append(path.name)
        print(f"생성: {path.name}")

    if missing:
        print("\n데이터가 없어 건너뛴 차트:")
        print("\n".join(missing))
    print(f"\n총 {len(made)}개 차트를 {OUT} 에 저장했습니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
