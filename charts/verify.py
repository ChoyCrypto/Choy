#!/usr/bin/env python3
"""설정된 Glassnode 지표 경로를 metadata API 로 일괄 검증한다.

  export GLASSNODE_API_KEY=...
  python verify.py

각 지표에 대해 경로가 유효한지, 내 플랜(tier)으로 접근 가능한지,
지원하는 자산·통화·주기가 무엇인지 보여준다. 실제로 차트를 그리기 전에
이걸 먼저 돌리면 402/403 이 어디서 날지 미리 알 수 있다.

Studio 차트 URL 과 API 경로는 다음과 같이 대응한다.
  studio.glassnode.com/charts/market.PriceUsdClose
  api.glassnode.com/v1/metrics/market/price_usd_close
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

import requests

import certs

TLS_STATUS = certs.setup()

sys.path.insert(0, str(Path(__file__).parent))

from glassnode import ENDPOINTS

METADATA = "https://api.glassnode.com/v1/metadata/metric"
STUDIO = "https://studio.glassnode.com/charts/"

OK, BAD, WARN = "✓", "✗", "!"


def studio_path(endpoint: str) -> str:
    """'market/price_usd_close' -> 'market.PriceUsdClose' (Studio URL 형식)."""
    group, _, metric = endpoint.partition("/")
    camel = "".join(p.title() for p in metric.split("_"))
    return f"{group}.{camel}"


def api_path(studio: str) -> str:
    """'market.PriceUsdClose' -> 'market/price_usd_close' (API 경로).

    숫자가 섞인 이름(Options25DeltaSkew1Month)은 어디서 끊어야 할지가
    모호해 정확하지 않을 수 있다. 그럴 때는 --search 로 실제 경로를 찾자.
    """
    group, _, camel = studio.partition(".")
    snake = re.sub(r"(?<!^)(?=[A-Z])", "_", camel).lower()
    return f"{group}/{snake}"


def list_metrics(api_key: str) -> list[str]:
    """계정에서 접근 가능한 전체 지표 경로 목록."""
    for url in (f"{METADATA}s", "https://api.glassnode.com/v1/metadata/metrics"):
        try:
            r = requests.get(url, params={"api_key": api_key}, timeout=30)
        except requests.RequestException:
            continue
        if r.status_code != 200:
            continue
        try:
            data = r.json()
        except ValueError:
            continue
        if isinstance(data, list):
            return sorted(
                (d.get("path", "") if isinstance(d, dict) else str(d)).lstrip("/")
                for d in data
            )
    raise RuntimeError("지표 목록을 가져오지 못했습니다. --path 로 개별 확인해 주세요.")


def check(endpoint: str, api_key: str, timeout: int = 20) -> tuple[str, str]:
    """(상태기호, 설명) 을 반환."""
    try:
        r = requests.get(METADATA, params={"path": f"/{endpoint}", "api_key": api_key},
                         timeout=timeout)
    except requests.exceptions.SSLError:
        return WARN, ("TLS 인증서 검증 실패 — 사내 프록시가 HTTPS 를 검사하는 환경입니다.\n"
                      "  해결: python -m pip install truststore   (설치 후 다시 실행)\n"
                      "  그래도 안 되면 사내 루트 인증서를 .pem 으로 내보낸 뒤\n"
                      '  $env:REQUESTS_CA_BUNDLE = "C:\\경로\\corp-root.pem" 로 지정하세요.')
    except requests.RequestException as e:
        return WARN, f"요청 실패: {e}"

    if r.status_code == 404:
        return BAD, "경로 없음 (지표명이 틀렸습니다)"
    if r.status_code in (401, 403):
        return BAD, f"인증/권한 거부 (HTTP {r.status_code}) — API 키 또는 플랜 확인"
    if r.status_code == 402:
        return WARN, "상위 플랜 전용 (웹에서 CSV 받아 data/ 에 넣으세요)"
    if r.status_code != 200:
        return WARN, f"예상 못 한 응답 HTTP {r.status_code}"

    try:
        meta = r.json()
    except ValueError:
        return WARN, "JSON 파싱 실패"

    bits = []
    for key, label in (("tier", "tier"), ("assets", "자산"),
                       ("currencies", "통화"), ("resolutions", "주기")):
        val = meta.get(key)
        if val is None:
            continue
        if isinstance(val, list):
            names = [v.get("symbol", v.get("id", str(v))) if isinstance(v, dict) else str(v)
                     for v in val]
            if key == "assets":
                bits.append(f"{label} {len(names)}종")
            else:
                bits.append(f"{label} {'/'.join(names[:6])}")
        else:
            bits.append(f"{label} {val}")
    return OK, ", ".join(bits) if bits else "사용 가능"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--path", help="임의의 경로 하나만 확인 "
                                  "(예: market/marketcap_dominance 또는 market.PriceUsdClose)")
    p.add_argument("--search", help="키워드로 실제 지표 경로를 검색 (예: dominance)")
    args = p.parse_args()

    api_key = os.environ.get("GLASSNODE_API_KEY")
    if not api_key:
        print("GLASSNODE_API_KEY 환경변수를 설정해 주세요.")
        return 1

    print(f"TLS: {TLS_STATUS}\n")

    if args.search:
        try:
            paths = list_metrics(api_key)
        except RuntimeError as e:
            print(e)
            return 1
        needle = args.search.lower()
        hits = [p_ for p_ in paths if needle in p_.lower()]
        for hit in hits:
            print(hit)
        print(f"\n전체 {len(paths)}개 중 {len(hits)}개 일치.")
        return 0

    if args.path:
        endpoint = api_path(args.path) if "." in args.path else args.path
        mark, detail = check(endpoint, api_key)
        print(f"{mark} {endpoint}\n  {detail}\n  Studio: {STUDIO}{studio_path(endpoint)}")
        return 0 if mark == OK else 1

    failed = 0
    width = max(len(k) for k in ENDPOINTS)
    for key, (endpoint, params) in ENDPOINTS.items():
        mark, detail = check(endpoint, api_key)
        if mark != OK:
            failed += 1
        print(f"{mark} {key:<{width}}  {endpoint}")
        print(f"  {detail}")
        if mark != OK:
            print(f"  Studio 링크(추정): {STUDIO}{studio_path(endpoint)}")
            print(f"  실제 경로 검색: python verify.py --search {endpoint.split('/')[-1][:8]}")

    print(f"\n{len(ENDPOINTS)}개 중 {len(ENDPOINTS) - failed}개 사용 가능.")
    if failed:
        print("사용 불가 항목은 --search 로 실제 경로를 찾아 glassnode.py 의 "
              "ENDPOINTS 를 고치거나, Studio 에서 CSV 를 받아 data/ 에 넣으면 됩니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
