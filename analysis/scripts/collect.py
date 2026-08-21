#!/usr/bin/env python3
"""
스테이블코인 아비트라지 분석용 일별 데이터 수집기.

데이터 소스: npm 레지스트리에 배포된 @fawazahmed0/currency-api 패키지.
각 버전(YYYY.M.D)이 해당 일자의 200+ 통화/암호화폐 환율 스냅샷을 담고 있다.
USD 기준(usd.min.json) 파일만 추출해 저장한다.
"""
import io, json, os, sys, tarfile
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

REGISTRY = "https://registry.npmjs.org/@fawazahmed0/currency-api"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
WORKERS = 12

# 분석 대상 티커만 보관해 저장 용량을 줄인다.
KEEP = [
    # 법정통화
    "usd", "eur", "gbp", "jpy", "chf", "sgd", "try", "brl", "cad", "aud",
    "nzd", "hkd", "krw", "cny", "mxn", "zar", "idr", "twd", "sek", "nok", "pln",
    # USD 스테이블코인
    "usdt", "usdc", "dai", "tusd", "usdp", "busd", "gusd", "usdd", "frax", "fei",
    # 비-USD 스테이블코인
    "eurc",
    # 참고자산
    "btc", "eth", "xaut",
]


def version_to_date(v: str) -> str | None:
    parts = v.split(".")
    if len(parts) != 3:
        return None
    try:
        y, m, d = (int(p) for p in parts)
    except ValueError:
        return None
    if y < 2000:
        return None
    return f"{y:04d}-{m:02d}-{d:02d}"


def fetch_one(session: requests.Session, version: str, tarball: str) -> tuple[str, str | None]:
    date = version_to_date(version)
    if date is None:
        return version, None
    dest = os.path.join(OUT, f"{date}.json")
    if os.path.exists(dest):
        return version, date

    for attempt in range(4):
        try:
            r = session.get(tarball, timeout=90)
            r.raise_for_status()
            with tarfile.open(fileobj=io.BytesIO(r.content), mode="r:gz") as tf:
                member = tf.extractfile("package/v1/currencies/usd.min.json")
                if member is None:
                    return version, None
                payload = json.load(member)
            rates = payload.get("usd", {})
            slim = {"date": payload.get("date", date),
                    "usd": {k: rates[k] for k in KEEP if k in rates}}
            tmp = dest + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(slim, fh)
            os.replace(tmp, dest)
            return version, date
        except Exception:
            if attempt == 3:
                return version, None
    return version, None


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    session = requests.Session()
    meta = session.get(REGISTRY, timeout=120).json()
    versions = {v: info["dist"]["tarball"]
                for v, info in meta["versions"].items()
                if version_to_date(v)}
    print(f"대상 버전 {len(versions)}개", flush=True)

    ok = fail = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(fetch_one, session, v, t) for v, t in versions.items()]
        for i, fut in enumerate(as_completed(futures), 1):
            _, date = fut.result()
            if date:
                ok += 1
            else:
                fail += 1
            if i % 50 == 0:
                print(f"  {i}/{len(versions)} 완료 (성공 {ok} / 실패 {fail})", flush=True)

    print(f"수집 완료: 성공 {ok}, 실패 {fail}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
