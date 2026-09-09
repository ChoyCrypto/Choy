#!/usr/bin/env python3
"""Draft outputs/RUN_REPORT.md from the three JSON summaries (normalize / update / verify).

Usage:
  python write_run_report.py --normalize RUN/logs/normalize_summary.json --update RUN/logs/update_summary.json \
      --verify RUN/logs/verify_summary.json --change-log RUN/logs/change_log.csv --out RUN/outputs/RUN_REPORT.md \
      [--run-date 20260909] [--excel-opened no]

Everything in the report comes from the logs, so numbers cannot drift from what was actually done.
Sections follow the required order: 결과 → 기준일·범위 → 수정 사항 → 미갱신·미검증 항목. Review the prose
afterwards; do not add claims (e.g. "Excel에서 확인") that the logs do not support.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path


def serial_to_text(x):
    try:
        return (date(1899, 12, 30) + timedelta(days=int(float(x)))).strftime("%Y/%m/%d")
    except (TypeError, ValueError):
        return "자동"

JUDGEMENT_KO = {"COMPLETE": "완료 — Glassnode 대상 범위 갱신 완료", "DRAFT": "DRAFT", "DO_NOT_DELIVER": "결과 엑셀 미제공"}


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8")) if p and Path(p).exists() else {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--normalize", required=True)
    ap.add_argument("--update", required=True)
    ap.add_argument("--verify", required=True)
    ap.add_argument("--change-log", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-date", default="")
    ap.add_argument("--excel-opened", default="no", choices=["yes", "no"])
    a = ap.parse_args()

    n, u, v = load(a.normalize), load(a.update), load(a.verify)
    judgement = v.get("judgement", "DRAFT" if u.get("status") != "COMPLETE_CANDIDATE" else "DRAFT")
    rows = []
    if Path(a.change_log).exists():
        with open(a.change_log, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    by_reason = Counter(r["reason"].split("(")[0].strip() for r in rows)
    by_ds = defaultdict(Counter)
    for r in rows:
        if r["dataset_id"]:
            by_ds[r["dataset_id"]][r["reason"].split("(")[0].strip()] += 1

    L = []
    L.append(f"# Glassnode Weekly 엑셀 갱신 보고서 ({a.run_date or u.get('run_id', '')})\n")
    L.append("## 1. 결과\n")
    L.append(f"- 판정: **{JUDGEMENT_KO.get(judgement, judgement)}**")
    L.append(f"- 결과 파일: `{u.get('out', '')}`")
    L.append(f"- 실행 식별자: {u.get('run_id') or n.get('run_id', '')}")
    L.append(f"- 검증: PASS {v.get('pass', 0)} / FAIL {v.get('fail', 0)} / 미검증 {v.get('unverified', 0)}; LibreOffice 재계산 {'수행' if v.get('recalculated') else '미수행'}; Excel 직접 열기 {'수행' if a.excel_opened == 'yes' else '미실시'}")
    L.append("- 범위: Glassnode 대상 7개 시트·차트 7개. 전체 Weekly 발간 검증이 아님.\n")

    L.append("## 2. 기준일·범위\n")
    L.append("| 항목 | 값 |\n|---|---|")
    L.append(f"| 목표 기준일(UTC) | {n.get('target_date', '')} ({n.get('target_date_origin', '')}) |")
    L.append(f"| 실제 공통 기준일 T | {u.get('T', '')} |")
    L.append(f"| 정규화 행 수 | {n.get('normalized_rows', '')} |")
    for ds, e in sorted(n.get("datasets", {}).items()):
        L.append(f"| {ds} CSV | {e.get('first_date', '')}~{e.get('last_date', '')} ({e.get('rows', '')}행, csv_unit {e.get('csv_unit', '')}→×{e.get('factor', '')}) |")
    L.append("")
    L.append("| 시트 | 원천 종료(행) | 신규 행 | 보고 종료(행) | 보고 방식 | 정비 |\n|---|---|---|---|---|---|")
    for name, s in u.get("sheets", {}).items():
        src, rep = s.get("source", {}), s.get("report", {})
        L.append(f"| {name} | {src.get('last_date', '')} (r{src.get('last_row', '')}) | {src.get('new_rows', 0)} | {rep.get('last_date', '') or '원천 공용'} (r{rep.get('last_row', '')}) | {rep.get('modes', '')} | 수식 정비 {rep.get('formula_repaired', 0)}, 정정 {rep.get('revised', 0)} |")
    L.append("")
    L.append("| 차트 | 시트 | 참조 종료행 | 날짜축 최대 |\n|---|---|---|---|")
    for ch in u.get("charts_updated", []):
        refs = ch.get("refs", [])
        L.append(f"| {ch['part'].split('/')[-1]} | {ch.get('sheet', '')} | {refs[0]['new'].split(':')[-1] if refs else ''} | {serial_to_text(ch.get('axis_max')) if ch.get('axis_max') else '자동'} |")
    L.append("")

    L.append("## 3. 수정 사항\n")
    L.append("| 사유 | 건수 |\n|---|---|")
    for reason, c in by_reason.most_common():
        L.append(f"| {reason} | {c} |")
    L.append("")
    notable = [r for r in rows if any(k in r["reason"] for k in ("정정", "복원", "정비", "URL", "변환"))]
    if notable:
        L.append("| 시트 | 셀 | 지표 | 날짜 | 이전값 | 변경값 | 사유 |\n|---|---|---|---|---|---|---|")
        for r in notable[:60]:
            L.append(f"| {r['sheet']} | {r['cell']} | {r['dataset_id']} | {r['date_utc']} | {str(r['old_value'])[:40]} | {str(r['new_value'])[:60]} | {r['reason'][:60]} |")
        if len(notable) > 60:
            L.append(f"\n(상위 60건. 전체는 `logs/change_log.csv` {len(notable)}건)")
    L.append("")
    url_issues = [(name, i) for name, s in u.get("sheets", {}).items() for i in s.get("url_issues", [])]
    if url_issues:
        L.append("저장 URL: " + "; ".join(f"{name} {i['cell']} {'정정' if i.get('fixed') else '미정정'} (현재 {i.get('current')})" for name, i in url_issues))
        L.append("")

    L.append("## 4. 미갱신·미검증 항목\n")
    items = list(v.get("reasons", []))
    if u.get("T") and n.get("target_date") and u["T"] != n["target_date"]:
        items.insert(0, f"목표 기준일 {n['target_date']} 미충족: 공통 유효 날짜 T={u['T']}까지만 반영")
    for p in n.get("problems", []):
        items.append(f"수집 목록 문제: {p}")
    for i in u.get("issues", []):
        items.append(i)
    if not v.get("recalculated"):
        items.append("실제 재계산 미수행 (fullCalcOnLoad만 설정)")
    if a.excel_opened != "yes":
        items.append("Excel 직접 열기 미실시 (LibreOffice 렌더러·재계산으로 대체)")
    seen = set()
    for it in items:
        if it not in seen:
            seen.add(it)
            L.append(f"- {it}")
    L.append("")
    L.append("### 대상 밖 점검 사항(out_of_scope, 이 실행에서 수정하지 않음)\n")
    L.append("- (BTC ETF 보고 날짜, ETH ETF 결측 행 합계 0, TOP 10 라벨·기준일 등 발견한 사항을 여기에 적고 수정하지 않았음을 명시)")
    L.append("")
    L.append("## 결과물\n")
    L.append("| 결과물 | 경로 |\n|---|---|")
    L.append(f"| 갱신 엑셀 | `{u.get('out', '')}` |")
    L.append(f"| 정규화 데이터 | `{n.get('out', '')}` |")
    L.append(f"| 변환 기록 | `{Path(a.change_log).parent / 'transform_manifest.csv'}` |")
    L.append(f"| 변경 기록 | `{a.change_log}` |")
    L.append(f"| 검증 보고 | `{v.get('qa_report', '')}` |")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {a.out} (judgement {judgement})")


if __name__ == "__main__":
    main()
