#!/usr/bin/env python3
"""Verify an updated Weekly workbook against the base file and normalized.csv, recalculating a copy
with LibreOffice so formula results are real, not just cached. Writes logs/qa_report.csv and a JSON
summary with the final judgement (COMPLETE / DRAFT / DO_NOT_DELIVER).

Usage:
  python verify_workbook.py --base BASE.xlsx --updated OUT.xlsx --normalized normalized.csv \
      --layout layout.json --target-date 2026/09/08 --qa-report RUN/logs/qa_report.csv \
      --summary RUN/logs/verify_summary.json --work-dir RUN/tmp [--render] [--no-recalc]

--render exports PDF/PNG pages through LibreOffice so the charts can be looked at (list in summary).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import warnings
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gn_common import (NS, Package, chart_axis_scaling, chart_refs, close, common_latest_date, eval_expr,  # noqa: E402
                       fmt_date, load_layout, parse_date, parse_range_ref, read_normalized,
                       recalc_with_libreoffice, render_with_libreoffice, sha256_file, split_ref, write_csv)

QA_COLUMNS = ["check_item", "target", "verdict", "detail"]


def norm_formula(f):
    return re.sub(r"[\s$]", "", (f or "")).lstrip("=").upper()


class QA:
    def __init__(self):
        self.rows = []

    def add(self, item, target, verdict, detail=""):
        self.rows.append({"check_item": item, "target": target, "verdict": verdict, "detail": detail})

    def count(self, v):
        return sum(1 for r in self.rows if r["verdict"] == v)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True)
    ap.add_argument("--updated", required=True)
    ap.add_argument("--normalized", required=True)
    ap.add_argument("--layout", required=True)
    ap.add_argument("--target-date", required=True)
    ap.add_argument("--qa-report", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--no-recalc", action="store_true")
    a = ap.parse_args()

    layout = load_layout(Path(a.layout))
    norm = read_normalized(Path(a.normalized))
    target = parse_date(a.target_date)
    required = layout.raw.get("required_datasets", list(layout.metrics))
    T = common_latest_date(norm, required, target)
    qa = QA()
    fatal = False
    summary = {"base": a.base, "updated": a.updated, "base_sha256": sha256_file(Path(a.base)), "updated_sha256": sha256_file(Path(a.updated)),
               "target_date": fmt_date(target), "T": fmt_date(T), "tolerance": "abs <= max(1e-12, |expected|*1e-12)"}
    if T is None:
        qa.add("공통 기준일", "전체", "FAIL", "필수 지표 공통 유효 날짜 없음")
        fatal = True

    base = Package(Path(a.base))
    try:
        upd = Package(Path(a.updated))
    except Exception as e:  # unreadable package
        qa.add("파일 열기", a.updated, "FAIL", str(e))
        write_csv(Path(a.qa_report), qa.rows, QA_COLUMNS)
        summary["judgement"] = "DO_NOT_DELIVER"
        Path(a.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        sys.exit(2)

    # ---- structure
    if base.sheet_names == upd.sheet_names:
        qa.add("시트 목록·순서", "전체", "PASS", f"{len(upd.sheet_names)} sheets")
    else:
        qa.add("시트 목록·순서", "전체", "FAIL", f"base {base.sheet_names} vs updated {upd.sheet_names}")
        fatal = True
    bc, uc = base.chart_parts(), upd.chart_parts()
    if len(bc) == len(uc):
        qa.add("차트 개수 보존", "전체", "PASS", f"{len(uc)} charts")
    else:
        qa.add("차트 개수 보존", "전체", "FAIL", f"base {len(bc)} vs updated {len(uc)}")
        fatal = True
    target_parts = {base.sheet_parts[n] for n in layout.target_names if n in base.sheet_parts}
    sheet_of = base.chart_sheet_map()
    target_chart_parts = {p for p, s in sheet_of.items() if s in layout.target_names}
    editable = target_parts | target_chart_parts | {"xl/styles.xml", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "[Content_Types].xml", "xl/calcChain.xml", "docProps/core.xml", "docProps/app.xml"}
    changed_out_of_scope = [p for p in base.parts if p not in editable and (p not in upd.parts or upd.parts[p] != base.parts[p])]
    added = [p for p in upd.parts if p not in base.parts]
    if changed_out_of_scope or added:
        qa.add("대상 밖 파트 불변", "전체", "FAIL", f"changed {changed_out_of_scope} added {added}")
        fatal = True
    else:
        qa.add("대상 밖 파트 불변", "전체", "PASS", f"{len(base.parts) - len(editable & set(base.parts))} parts byte-identical (out-of-scope sheets, their charts, drawings, shared strings)")
    for n in base.sheet_names:
        if n not in layout.target_names:
            same = base.parts[base.sheet_parts[n]] == upd.parts.get(upd.sheet_parts.get(n, ""), b"")
            qa.add("대상 밖 시트 불변(out_of_scope)", n, "PASS" if same else "FAIL", "byte-identical" if same else "sheet XML differs")
            fatal = fatal or not same

    # ---- values per target sheet
    styles = upd.styles()
    expected_formula_cells = {}   # (sheet, ref) -> expected value, for the recalculation check
    chain_dates = []
    if T:
        first = min(sl.report_start for sl in layout.sheets)
        chain_dates = sorted({first, T, T.fromordinal(T.toordinal() - 7), date(T.year, T.month, 1), first.fromordinal(first.toordinal() + 30), T.fromordinal(T.toordinal() - 60)})
        chain_dates = [d for d in chain_dates if first <= d <= T]
    for sl in layout.sheets:
        if sl.name not in upd.sheet_parts:
            qa.add("대상 시트 존재", sl.name, "FAIL", "missing")
            fatal = True
            continue
        cells = upd.cells(sl.name)
        base_cells = base.cells(sl.name)
        # error cells introduced
        new_err = [c.ref for c in cells.values() if c.error and not (c.ref in base_cells and base_cells[c.ref].error)]
        qa.add("새 오류 셀 없음", sl.name, "PASS" if not new_err else "FAIL", ", ".join(new_err[:20]))
        fatal = fatal or bool(new_err)
        old_err = [c.ref for c in base_cells.values() if c.error]
        if old_err:
            qa.add("기존 오류 셀(대상 내, 별도 보고)", sl.name, "INFO", ", ".join(old_err[:20]))

        regions = [("원천", sl.source_date_col, sl.source_start, list(sl.source_cols))]
        if not sl.shared_regions:
            regions.append(("보고", sl.report_date_col, sl.report_start, [rc.col for rc in sl.report_cols]))
        last_rows = {}
        for label, dcol, start, vcols in regions:
            last = max((c.row for c in cells.values() if c.col in [dcol] + vcols and c.value not in (None, "")), default=1)
            last_rows[label] = last
            bad_dates, bad_fmt, gaps = [], [], []
            for r in range(2, last + 1):
                c = cells.get(f"{dcol}{r}")
                d = upd.cell_date(c)
                exp = start.fromordinal(start.toordinal() + r - 2)
                if d is None:
                    gaps.append(r)
                elif d != exp or not isinstance(c.value, float):
                    bad_dates.append(f"{dcol}{r}={c.value}")
                elif styles.format_code_of(c.style) != layout.date_format:
                    bad_fmt.append(f"{dcol}{r}:{styles.format_code_of(c.style)}")
            last_date = start.fromordinal(start.toordinal() + last - 2)
            ok = not (bad_dates or gaps) and T is not None and last_date >= T
            qa.add(f"{label} 날짜 연속·종료일", sl.name, "PASS" if ok else "FAIL",
                   f"{fmt_date(start)}..{fmt_date(last_date)} rows 2..{last}" + (f"; gaps {gaps}" if gaps else "") + (f"; bad {bad_dates[:5]}" if bad_dates else "") + (f"; T={fmt_date(T)}" if T and last_date < T else ""))
            fatal = fatal or bool(bad_dates)
            qa.add(f"{label} 날짜 표시 형식 {layout.date_format}", sl.name, "PASS" if not bad_fmt else "FAIL", ", ".join(bad_fmt[:10]))
            # counts
            missing_cells = sum(1 for r in range(2, last + 1) for vc in vcols if (cells.get(f"{vc}{r}") is None or cells[f"{vc}{r}"].value in (None, "")))
            qa.add(f"{label} 행 수·결측 수", sl.name, "INFO", f"rows {last - 1}, empty value cells {missing_cells}")

        # source values vs normalized
        mism, unverified, checked = [], [], 0
        for r in range(2, last_rows["원천"] + 1):
            d = sl.source_start.fromordinal(sl.source_start.toordinal() + r - 2)
            if T and d > T:
                continue
            for vc, ds in sl.source_cols.items():
                c = cells.get(f"{vc}{r}")
                v = c.value if c is not None else None
                n = norm.get((ds, d))
                if n is None:
                    if v not in (None, ""):
                        unverified.append(f"{vc}{r}({fmt_date(d)})")
                    continue
                checked += 1
                if not (isinstance(v, float) and close(v, n["value"])):
                    mism.append(f"{vc}{r}({fmt_date(d)}): sheet {v} vs csv {n['value']}")
        qa.add("원천값 = 정규화값", sl.name, "PASS" if not mism else "FAIL", f"{checked} cells checked" + (f"; mismatches {mism[:5]}" if mism else ""))
        if unverified:
            qa.add("원천 보존값(미검증)", sl.name, "UNVERIFIED", f"{len(unverified)} cells kept without CSV backing: {unverified[:10]}")

        # report values / formulas
        if not sl.shared_regions:
            rmism, fmism, cache_bad, nchk = [], [], [], 0
            for r in range(2, last_rows["보고"] + 1):
                d = sl.report_start.fromordinal(sl.report_start.toordinal() + r - 2)
                if T and d > T:
                    continue
                src = {}
                for scol, ds in sl.source_cols.items():
                    sc = cells.get(f"{scol}{sl.source_row(d)}")
                    src[ds] = sc.value if sc is not None and isinstance(sc.value, float) else None
                for rc in sl.report_cols:
                    ref = f"{rc.col}{r}"
                    c = cells.get(ref)
                    expected = eval_expr(rc.expr, src)
                    if expected is None:
                        if c is not None and isinstance(c.value, float):
                            rmism.append(f"{ref}: value {c.value} but inputs missing")
                        continue
                    nchk += 1
                    if c is None:
                        rmism.append(f"{ref}: empty, expected {expected}")
                        continue
                    if c.formula is not None or c.shared:
                        want = rc.template
                        for m in re.finditer(r"\{src:([A-Za-z0-9_]+)\}", rc.template):
                            want = want.replace(m.group(0), f"{sl.source_col_of(m.group(1))}{sl.source_row(d)}")
                        if norm_formula(c.formula) != norm_formula(want):
                            fmism.append(f"{ref}: ={c.formula} (expected {want})")
                        if not (isinstance(c.value, float) and close(c.value, expected)):
                            cache_bad.append(f"{ref}: cached {c.value} vs {expected}")
                        expected_formula_cells[(sl.name, ref)] = expected
                    else:
                        if rc.kind == "formula":
                            fmism.append(f"{ref}: constant {c.value}, expected formula")
                        elif not (isinstance(c.value, float) and close(c.value, expected)):
                            rmism.append(f"{ref}: {c.value} vs source {expected}")
            qa.add("보고값 = 동일 날짜 원천 기반 기대값", sl.name, "PASS" if not rmism else "FAIL", f"{nchk} cells" + (f"; {rmism[:5]}" if rmism else ""))
            qa.add("보고 수식 = 동일 날짜 원천 참조", sl.name, "PASS" if not fmism else "FAIL", "" if not fmism else "; ".join(fmism[:5]))
            qa.add("보고 수식 캐시값 = 기대값", sl.name, "PASS" if not cache_bad else "FAIL", "" if not cache_bad else "; ".join(cache_bad[:5]))
        # chain check on sample dates
        for d in chain_dates:
            if d < sl.source_start:
                continue
            parts = []
            okc = True
            for scol, ds in sl.source_cols.items():
                n = norm.get((ds, d))
                sc = cells.get(f"{scol}{sl.source_row(d)}")
                sv = sc.value if sc else None
                good = n is not None and isinstance(sv, float) and close(sv, n["value"])
                okc &= good
                parts.append(f"{ds}: csv {n['value'] if n else None} → {scol}{sl.source_row(d)}={sv}")
            if not sl.shared_regions:
                for rc in sl.report_cols:
                    rcell = cells.get(f"{rc.col}{sl.report_row(d)}")
                    parts.append(f"{rc.col}{sl.report_row(d)}={rcell.value if rcell else None}" + (f" [={rcell.formula}]" if rcell and rcell.formula else ""))
            qa.add("대조 표본(CSV→정규화→원천→보고)", f"{sl.name} {fmt_date(d)}", "PASS" if okc else "FAIL", "; ".join(parts))
        # URL cells
        for cell, ds in sl.url_cells.items():
            c = cells.get(cell)
            want = layout.metrics[ds]["metric_path"]
            ok = c is not None and want in str(c.value)
            qa.add("저장 URL 지표 일치", f"{sl.name} {cell}", "PASS" if ok else "FAIL", f"{c.value if c else None} (expects {want})")

    # ---- charts on target sheets
    last_report = {}
    for sl in layout.sheets:
        if sl.name not in upd.sheet_parts:
            continue
        cells = upd.cells(sl.name)
        dcol = sl.source_date_col if sl.shared_regions else sl.report_date_col
        last_report[sl.name] = max((c.row for c in cells.values() if c.col == dcol and c.value not in (None, "")), default=1)
    usheet_of = upd.chart_sheet_map()
    t_serial = upd.dates.to_serial(T) if T else None
    for part in uc:
        sname = usheet_of.get(part)
        sl = layout.sheet(sname) if sname else None
        if sl is None:
            same = upd.parts[part] == base.parts.get(part)
            qa.add("대상 밖 차트 불변", part, "PASS" if same else "FAIL", sname or "")
            fatal = fatal or not same
            continue
        root = upd.xml(part)
        cells = upd.cells(sname)
        problems = []
        n_refs = 0
        for ser, kind, ref_el, f_el in chart_refs(root):
            pr = parse_range_ref(f_el.text or "")
            if not pr or pr[0] != sname:
                continue
            _, c1, r1, c2, r2 = pr
            n_refs += 1
            if r2 < last_report[sname]:
                problems.append(f"{kind} {f_el.text} ends before last row {last_report[sname]}")
            cache = ref_el.find("c:numCache", NS)
            if cache is None:
                cache = ref_el.find("c:strCache", NS)
            if cache is None:
                problems.append(f"{kind} {f_el.text}: no cache")
                continue
            pc = cache.find("c:ptCount", NS)
            if pc is None or int(pc.get("val")) != r2 - r1 + 1:
                problems.append(f"{kind} {f_el.text}: ptCount {pc.get('val') if pc is not None else None} != {r2 - r1 + 1}")
            bad = 0
            for pt in cache.findall("c:pt", NS):
                idx = int(pt.get("idx"))
                c = cells.get(f"{c1}{r1 + idx}")
                v = c.value if c is not None else None
                txt = pt.find("c:v", NS).text
                if isinstance(v, float):
                    try:
                        if not close(float(txt), v):
                            bad += 1
                    except ValueError:
                        bad += 1
                elif v is None:
                    bad += 1
            if bad:
                problems.append(f"{kind} {f_el.text}: {bad} cache points differ from cells")
        axis_info = []
        base_root = base.xml(part) if part in base.parts else None
        base_ax = list(chart_axis_scaling(base_root)) if base_root is not None else []
        for i, (ax, sc) in enumerate(chart_axis_scaling(root)):
            mn, mx = sc.find("c:min", NS), sc.find("c:max", NS)
            axis_info.append(f"min={mn.get('val') if mn is not None else None} max={mx.get('val') if mx is not None else None}")
            if i < len(base_ax):
                bmn = base_ax[i][1].find("c:min", NS)
                if (bmn is None) != (mn is None) or (bmn is not None and bmn.get("val") != mn.get("val")):
                    problems.append("axis min changed")
                bmx = base_ax[i][1].find("c:max", NS)
                if bmx is not None and mx is not None and t_serial and float(mx.get("val")) < max(float(bmx.get("val")), t_serial):
                    problems.append(f"axis max {mx.get('val')} < required {max(float(bmx.get('val')), t_serial)}")
        qa.add("차트 참조·캐시·날짜축", f"{sname} {part}", "PASS" if not problems and n_refs else "FAIL", f"{n_refs} refs to last row {last_report[sname]}; {'; '.join(axis_info)}" + ("; " + "; ".join(problems) if problems else ""))
    n_target_charts = sum(1 for p in uc if usheet_of.get(p) in layout.target_names)
    qa.add("대상 차트 수", "전체", "PASS" if n_target_charts == len(layout.sheets) else "WARN", f"{n_target_charts} charts on {len(layout.sheets)} target sheets")

    # ---- recalculation through LibreOffice
    work = Path(a.work_dir)
    recalc_done = False
    if not a.no_recalc and not fatal:
        rc = recalc_with_libreoffice(Path(a.updated), work / "recalc")
        if rc is None:
            qa.add("실제 재계산(LibreOffice)", "전체", "UNVERIFIED", "LibreOffice 미설치/실패: 재계산 미실시")
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                from openpyxl import load_workbook
                wbv = load_workbook(rc, data_only=True)
            bad = []
            for (sname, ref), exp in expected_formula_cells.items():
                v = wbv[sname][ref].value
                if not (isinstance(v, (int, float)) and close(float(v), exp)):
                    bad.append(f"{sname}!{ref}: recalculated {v} vs {exp}")
            qa.add("실제 재계산(LibreOffice) 수식값 = 기대값", "전체", "PASS" if not bad else "FAIL", f"{len(expected_formula_cells)} formula cells" + (f"; {bad[:5]}" if bad else ""))
            errs = []
            for sname in layout.target_names:
                if sname in wbv.sheetnames:
                    for row in wbv[sname].iter_rows():
                        for c in row:
                            if isinstance(c.value, str) and c.value.startswith("#"):
                                errs.append(f"{sname}!{c.coordinate}={c.value}")
            qa.add("재계산 후 오류값 없음", "대상 시트", "PASS" if not errs else "FAIL", ", ".join(errs[:10]))
            recalc_done = True
            summary["recalculated_copy"] = str(rc)
    elif fatal:
        qa.add("실제 재계산(LibreOffice)", "전체", "UNVERIFIED", "구조 검사 실패로 생략")
    qa.add("Excel 직접 열기", "전체", "UNVERIFIED", "Excel 미실시(LibreOffice 렌더러/재계산만 수행)")
    if a.render and not fatal:
        pngs = render_with_libreoffice(Path(a.updated), work / "render")
        summary["render_pages"] = [str(p) for p in pngs]
        qa.add("차트 렌더링(LibreOffice→PDF/PNG)", "전체", "INFO" if pngs else "UNVERIFIED", f"{len(pngs)} pages: 대상 차트 7개의 최신 날짜 표시는 이미지를 열어 확인" if pngs else "렌더링 실패")

    # ---- judgement
    fails = qa.count("FAIL")
    unverified = qa.count("UNVERIFIED") - 1  # 'Excel 직접 열기' is always reported, not counted
    if fatal:
        judgement = "DO_NOT_DELIVER"
    elif fails or T is None or T != target or unverified > 0 or not recalc_done:
        judgement = "DRAFT"
    else:
        judgement = "COMPLETE"
    summary.update({"judgement": judgement, "fail": fails, "unverified": unverified, "pass": qa.count("PASS"), "recalculated": recalc_done,
                    "qa_report": a.qa_report, "reasons": [f"{r['check_item']} [{r['target']}]: {r['detail']}" for r in qa.rows if r["verdict"] in ("FAIL", "UNVERIFIED")]})
    write_csv(Path(a.qa_report), qa.rows, QA_COLUMNS)
    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    for r in qa.rows:
        if r["verdict"] != "PASS":
            print(f"  {r['verdict']:10} {r['check_item']} [{r['target']}] {r['detail'][:200]}")
    sys.exit(0 if judgement == "COMPLETE" else (1 if judgement == "DRAFT" else 2))


if __name__ == "__main__":
    main()
