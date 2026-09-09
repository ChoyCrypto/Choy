#!/usr/bin/env python3
"""Write normalised Glassnode data into a COPY of the Weekly workbook, extending source regions,
report regions (constants or formulas, following each column's existing style) and the existing
charts' references/caches, without touching anything else in the package.

Usage:
  python update_workbook.py --base BASE.xlsx --normalized normalized.csv --layout layout.json \
      --target-date 2026/09/08 --out-dir RUN/outputs --run-date 20260909 \
      --change-log RUN/logs/change_log.csv --summary RUN/logs/update_summary.json [--run-id ID] [--no-past-revisions]

  (or --out PATH instead of --out-dir/--run-date; with --out-dir the file is named
   "<run-date> 디지털자산 Weekly 데이터_갱신.xlsx", plus "_DRAFT" when T < target date)

Exit 0 = written (status in summary: COMPLETE_CANDIDATE or DRAFT), 2 = nothing written (no common
valid date, or the sheet structure does not match the layout).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gn_common import (NS, NS_CHART, Cell, Package, SheetLayout, chart_axis_scaling, chart_refs, close,  # noqa: E402
                       common_latest_date, eval_expr, fmt_date, load_layout, make_range_ref, parse_date,
                       parse_range_ref, read_normalized, set_ref_cache, write_csv)

LOG_COLUMNS = ["run_id", "dataset_id", "date_utc", "sheet", "cell", "old_value", "new_value", "reason"]


def norm_formula(f: Optional[str]) -> str:
    return re.sub(r"[\s$]", "", (f or "")).lstrip("=").upper()


class StructureError(Exception):
    pass


class Updater:
    def __init__(self, pkg: Package, layout, norm, T: date, run_id: str, allow_past: bool):
        self.pkg, self.layout, self.norm, self.T, self.run_id, self.allow_past = pkg, layout, norm, T, run_id, allow_past
        self.log: List[dict] = []
        self.styles = pkg.styles()
        self.summary: Dict[str, dict] = {}
        self.issues: List[str] = []
        self.last_report_row: Dict[str, int] = {}

    # ------------------------------------------------------------------ helpers
    def _log(self, ds, d, sheet, cell, old, new, reason):
        self.log.append({"run_id": self.run_id, "dataset_id": ds or "", "date_utc": fmt_date(d) if d else "", "sheet": sheet,
                         "cell": cell, "old_value": "" if old is None else old, "new_value": "" if new is None else new, "reason": reason})

    def _value(self, ds: str, d: date) -> Optional[float]:
        r = self.norm.get((ds, d))
        return r["value"] if r else None

    def _col_style(self, cells: Dict[str, Cell], col: str, upto: int) -> Optional[str]:
        for r in range(upto, 1, -1):
            c = cells.get(f"{col}{r}")
            if c is not None and c.style is not None:
                return c.style
        return None

    def _date_style(self, base_style: Optional[str]) -> str:
        return self.styles.with_format(base_style, self.layout.date_format)

    # ------------------------------------------------------------------ regions
    def _region_last_row(self, cells: Dict[str, Cell], cols: List[str]) -> int:
        last = 1
        for c in cells.values():
            if c.col in cols and c.value not in (None, "") and c.row > last:
                last = c.row
        return last

    def _fix_dates(self, sl: SheetLayout, cells: Dict[str, Cell], date_col: str, start: date, value_cols: List[str], label: str) -> int:
        """Make the date column a clean daily sequence from `start` up to the last existing row.
        Returns the last existing row. Raises StructureError when an existing date contradicts the layout."""
        name = sl.name
        last = self._region_last_row(cells, [date_col] + value_cols)
        fmt_changed = 0
        for r in range(2, last + 1):
            expected = start.fromordinal(start.toordinal() + (r - 2))
            c = cells.get(f"{date_col}{r}")
            d = self.pkg.cell_date(c)
            row_has_values = any(cells.get(f"{vc}{r}") is not None and cells[f"{vc}{r}"].value not in (None, "") for vc in value_cols)
            if d is None:
                if not row_has_values and c is None:
                    continue
                # date missing but the row carries values -> restore the date the sequence implies
                csv_vals = {vc: self._value(ds, expected) for vc, ds in sl.source_cols.items() if vc in value_cols}
                self.pkg.write_number(name, f"{date_col}{r}", self.pkg.dates.to_serial(expected), self._date_style(self._col_style(cells, date_col, r)))
                self._log("", expected, name, f"{date_col}{r}", None, fmt_date(expected),
                          f"{label} 날짜 누락 복원(연속 일자 기준; 동일 행 값은 CSV로 재검증: {', '.join(f'{k}={v}' for k, v in csv_vals.items())})")
                continue
            if d != expected:
                raise StructureError(f"{name} {date_col}{r} = {fmt_date(d)}, layout expects {fmt_date(expected)} (daily rows from {fmt_date(start)})")
            if isinstance(c.value, str):
                self.pkg.write_number(name, c.ref, self.pkg.dates.to_serial(d), self._date_style(self._col_style(cells, date_col, r)))
                self._log("", d, name, c.ref, c.value, fmt_date(d), f"{label} 문자열 날짜 → 날짜값 변환")
            elif self.styles.format_code_of(c.style) != self.layout.date_format:
                self.pkg.set_style(name, c.ref, self._date_style(c.style))
                fmt_changed += 1
        if fmt_changed:
            self._log("", None, name, f"{date_col}2:{date_col}{last}", None, self.layout.date_format, f"{label} 날짜 표시 형식 통일 ({fmt_changed}셀)")
        return last

    def update_source(self, sl: SheetLayout):
        name = sl.name
        cells = self.pkg.cells(name)
        vcols = list(sl.source_cols)
        last = self._fix_dates(sl, cells, sl.source_date_col, sl.source_start, vcols, "원천")
        cells = self.pkg.cells(name)
        t_row = sl.source_row(self.T)
        stats = {"existing_last_row": last, "new_rows": 0, "revised": 0, "preserved_unverified": 0, "missing_written_as_blank": 0}
        date_style = self._date_style(self._col_style(cells, sl.source_date_col, last))
        col_styles = {vc: self._col_style(cells, vc, last) for vc in vcols}
        d = sl.source_start
        while sl.source_row(d) <= max(t_row, last):
            r = sl.source_row(d)
            if d <= self.T:
                if r > last:
                    self.pkg.write_number(name, f"{sl.source_date_col}{r}", self.pkg.dates.to_serial(d), date_style)
                    stats["new_rows"] += 1
                for vc in vcols:
                    ds = sl.source_cols[vc]
                    ref = f"{vc}{r}"
                    existing = cells.get(ref)
                    old = existing.value if existing is not None else None
                    v = self._value(ds, d)
                    if v is None:
                        if old not in (None, ""):
                            stats["preserved_unverified"] += 1
                            self._log(ds, d, name, ref, old, old, "CSV 결측 → 기존값 보존(미검증)")
                        else:
                            stats["missing_written_as_blank"] += 1
                            self._log(ds, d, name, ref, None, None, "CSV 결측·기존값 없음 → 빈칸 유지(0 대체 금지)")
                        continue
                    if isinstance(old, float) and close(old, v):
                        continue
                    if old not in (None, "") and not self.allow_past:
                        self._log(ds, d, name, ref, old, v, "CSV와 불일치(과거 정정 비활성화로 보존)")
                        continue
                    self.pkg.write_number(name, ref, v, col_styles[vc])
                    if old in (None, ""):
                        self._log(ds, d, name, ref, None, v, "신규 반영" if r > last else "빈 셀 채움")
                    else:
                        stats["revised"] += 1
                        self._log(ds, d, name, ref, old, v, "CSV 기준 과거값 정정")
            d = d.fromordinal(d.toordinal() + 1)
        self.pkg.update_dimension(name)
        stats["last_row"] = max(t_row, last)
        stats["last_date"] = fmt_date(sl.source_start.fromordinal(sl.source_start.toordinal() + stats["last_row"] - 2))
        self.summary.setdefault(name, {})["source"] = stats

    def _source_values(self, sl: SheetLayout, cells: Dict[str, Cell], d: date) -> Dict[str, Optional[float]]:
        """Values of every dataset in the sheet's source region for date d (post-update, as stored)."""
        r = sl.source_row(d)
        out = {}
        for col, ds in sl.source_cols.items():
            c = cells.get(f"{col}{r}")
            out[ds] = c.value if c is not None and isinstance(c.value, float) else None
        return out

    def _resolve_template(self, sl: SheetLayout, template: str, d: date) -> str:
        def rep(m):
            col = sl.source_col_of(m.group(1))
            if col is None:
                raise StructureError(f"{sl.name}: template needs {m.group(1)} but it is not a source column")
            return f"{col}{sl.source_row(d)}"
        return re.sub(r"\{src:([A-Za-z0-9_]+)\}", rep, template)

    def update_report(self, sl: SheetLayout):
        name = sl.name
        if sl.shared_regions:
            self.last_report_row[name] = self.summary[name]["source"]["last_row"]
            self.summary[name]["report"] = {"same_as_source": True, "last_row": self.last_report_row[name]}
            return
        cells = self.pkg.cells(name)
        vcols = [rc.col for rc in sl.report_cols]
        last = self._fix_dates(sl, cells, sl.report_date_col, sl.report_start, vcols, "보고")
        cells = self.pkg.cells(name)
        t_row = sl.report_row(self.T)
        stats = {"existing_last_row": last, "new_rows": 0, "revised": 0, "formula_repaired": 0, "cache_refreshed": 0, "not_computable": 0, "unverified_copy": 0, "modes": {}}
        date_style = self._date_style(self._col_style(cells, sl.report_date_col, last))
        col_styles = {vc: self._col_style(cells, vc, last) for vc in vcols}
        # each copy column follows its existing convention (constants vs formulas)
        modes = {}
        for rc in sl.report_cols:
            if rc.kind == "formula":
                modes[rc.col] = "formula"
            else:
                existing = [cells[f"{rc.col}{r}"] for r in range(2, last + 1) if f"{rc.col}{r}" in cells]
                nf = sum(1 for c in existing if c.formula is not None or c.shared)
                modes[rc.col] = "formula" if existing and nf * 2 >= len(existing) else "constant"
        stats["modes"] = modes
        d = sl.report_start
        while sl.report_row(d) <= max(t_row, last):
            r = sl.report_row(d)
            if d <= self.T:
                if r > last:
                    self.pkg.write_number(name, f"{sl.report_date_col}{r}", self.pkg.dates.to_serial(d), date_style)
                    stats["new_rows"] += 1
                src = self._source_values(sl, cells, d)
                for rc in sl.report_cols:
                    ref = f"{rc.col}{r}"
                    existing = cells.get(ref)
                    old = existing.value if existing is not None else None
                    expected = eval_expr(rc.expr, src)
                    ds = rc.inputs[0] if rc.inputs else ""
                    verified = all(self.norm.get((i, d)) is not None for i in rc.inputs)
                    if expected is None:
                        stats["not_computable"] += 1
                        if old not in (None, ""):
                            self._log(ds, d, name, ref, old, old, "계산 불가(원천 결측/0) → 기존값 보존·검토 필요")
                        else:
                            self._log(ds, d, name, ref, None, None, "계산 불가(원천 결측/0) → 빈칸 유지")
                        continue
                    if modes[rc.col] == "constant":
                        if isinstance(old, float) and close(old, expected):
                            continue
                        self.pkg.write_number(name, ref, expected, col_styles[rc.col])
                        if old in (None, ""):
                            self._log(ds, d, name, ref, None, expected, "신규 반영(원천 복제)")
                        else:
                            stats["revised"] += 1
                            self._log(ds, d, name, ref, old, expected, "원천과 불일치 → 동일 날짜 원천값으로 정정")
                    else:
                        want = self._resolve_template(sl, rc.template, d)
                        have = existing.formula if existing is not None else None
                        if existing is not None and (existing.formula is not None or existing.shared) and norm_formula(have) == norm_formula(want):
                            if not (isinstance(old, float) and close(old, expected)):
                                self.pkg.set_cached_value(name, ref, expected)
                                stats["cache_refreshed"] += 1
                            continue
                        self.pkg.write_formula(name, ref, want, expected, col_styles[rc.col])
                        if existing is None or old in (None, ""):
                            self._log(ds, d, name, ref, None, want, "신규 수식 확장")
                        elif existing.formula is None and not existing.shared:
                            stats["formula_repaired"] += 1
                            self._log(ds, d, name, ref, old, f"{want} (={expected!r})", "상수 → 동일 날짜 원천 참조 수식으로 정비")
                        else:
                            stats["formula_repaired"] += 1
                            self._log(ds, d, name, ref, have, want, "수식이 같은 날짜 원천을 참조하지 않아 정비")
                    if not verified:
                        stats["unverified_copy"] += 1
            d = d.fromordinal(d.toordinal() + 1)
        self.pkg.update_dimension(name)
        stats["last_row"] = max(t_row, last)
        stats["last_date"] = fmt_date(sl.report_start.fromordinal(sl.report_start.toordinal() + stats["last_row"] - 2))
        self.last_report_row[name] = stats["last_row"]
        self.summary[name]["report"] = stats

    def check_urls(self, sl: SheetLayout):
        """URL cells must name the metric actually stored next to them. The manifest's source_url is the
        evidence; when it carries the expected metric_path it replaces a wrong/missing URL (logged)."""
        cells = self.pkg.cells(sl.name)
        for cell, ds in sl.url_cells.items():
            c = cells.get(cell)
            cur = c.value if c is not None else None
            want = self.layout.metrics[ds]["metric_path"]
            rec = next((r for (k, _), r in self.norm.items() if k == ds and r.get("source_url")), None)
            if cur is not None and want in str(cur):
                continue
            issue = {"cell": cell, "current": cur, "expected_metric": want, "manifest_source_url": rec["source_url"] if rec else None}
            if rec and want in rec["source_url"]:
                self.pkg.write_string(sl.name, cell, rec["source_url"], c.style if c else None)
                self._log(ds, None, sl.name, cell, cur, rec["source_url"], "저장 URL이 원천 지표와 달라 수집 목록 source_url로 정정")
                issue["fixed"] = True
            else:
                issue["fixed"] = False
                self.issues.append(f"{sl.name} {cell}: URL does not match {want} and manifest gives no usable source_url")
            self.summary[sl.name].setdefault("url_issues", []).append(issue)

    # ------------------------------------------------------------------ charts
    def update_charts(self):
        sheet_of = self.pkg.chart_sheet_map()
        report = []
        t_serial = self.pkg.dates.to_serial(self.T)
        for part in self.pkg.chart_parts():
            root = self.pkg.xml(part)
            touched = False
            entry = {"part": part, "sheet": sheet_of.get(part), "refs": [], "axis_max": None}
            for ser, kind, ref_el, f_el in chart_refs(root):
                pr = parse_range_ref(f_el.text or "")
                if not pr:
                    continue
                sheet, c1, r1, c2, r2 = pr
                sl = self.layout.sheet(sheet)
                if sl is None or c1 != c2 or sheet not in self.last_report_row:
                    continue
                region_cols = {sl.report_date_col} | {rc.col for rc in sl.report_cols}
                if sl.shared_regions:
                    region_cols = {sl.source_date_col} | set(sl.source_cols)
                if c1 not in region_cols:
                    continue
                new_r2 = max(r2, self.last_report_row[sheet])
                cells = self.pkg.cells(sheet)
                is_date = c1 in (sl.report_date_col, sl.source_date_col)
                vals = []
                for r in range(r1, new_r2 + 1):
                    c = cells.get(f"{c1}{r}")
                    v = c.value if c is not None else None
                    if isinstance(v, str):
                        pd = parse_date(v) if is_date else None
                        v = float(self.pkg.dates.to_serial(pd)) if pd else v
                    vals.append(v if isinstance(v, float) else (None if v in (None, "") else v))
                numeric = all(v is None or isinstance(v, float) for v in vals)
                old_f = f_el.text
                f_el.text = make_range_ref(sheet, c1, r1, new_r2)
                if numeric and ref_el.tag == f"{{{NS_CHART}}}strRef":
                    ref_el.tag = f"{{{NS_CHART}}}numRef"
                    self._log("", None, sheet, part, "strRef", "numRef", f"차트 {kind} 참조를 숫자(날짜) 참조로 변경")
                set_ref_cache(ref_el, vals, numeric, self.layout.date_format if is_date else "General")
                entry["refs"].append({"kind": kind, "old": old_f, "new": f_el.text, "points": len(vals)})
                touched = True
            if touched:
                for ax, sc in chart_axis_scaling(root):
                    mx = sc.find("c:max", NS)
                    if mx is not None:
                        cur = float(mx.get("val"))
                        if cur < t_serial:
                            mx.set("val", str(t_serial))
                            self._log("", self.T, entry["sheet"] or "", part, cur, t_serial, "날짜축 최대값을 T로 갱신")
                        entry["axis_max"] = float(mx.get("val"))
                self.pkg.mark(part)
                report.append(entry)
        return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True)
    ap.add_argument("--normalized", required=True)
    ap.add_argument("--layout", required=True)
    ap.add_argument("--target-date", required=True, help="yyyy/mm/dd (UTC) target base date from the collection manifest")
    ap.add_argument("--out")
    ap.add_argument("--out-dir")
    ap.add_argument("--run-date", help="KST run date yyyymmdd used in the output file name")
    ap.add_argument("--change-log", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--run-id", default="")
    ap.add_argument("--no-past-revisions", action="store_true", help="log mismatches on past dates instead of overwriting")
    a = ap.parse_args()

    layout = load_layout(Path(a.layout))
    norm = read_normalized(Path(a.normalized))
    target = parse_date(a.target_date)
    required = layout.raw.get("required_datasets", list(layout.metrics))
    T = common_latest_date(norm, required, target)
    summary = {"base": a.base, "target_date": fmt_date(target), "T": fmt_date(T), "run_id": a.run_id}
    if T is None:
        summary["status"] = "ABORT_NO_COMMON_DATE"
        summary["message"] = "필수 지표 전부에 유효값이 있는 공통 날짜가 없어 엑셀 갱신을 중단"
        Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(a.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        sys.exit(2)
    status = "COMPLETE_CANDIDATE" if T == target else "DRAFT"
    if a.out:
        out = Path(a.out)
    else:
        if not (a.out_dir and a.run_date):
            ap.error("--out or (--out-dir and --run-date) required")
        out = Path(a.out_dir) / f"{a.run_date} 디지털자산 Weekly 데이터_갱신{'_DRAFT' if status == 'DRAFT' else ''}.xlsx"

    pkg = Package(Path(a.base))
    up = Updater(pkg, layout, norm, T, a.run_id, allow_past=not a.no_past_revisions)
    try:
        for sl in layout.sheets:
            if sl.name not in pkg.sheet_parts:
                raise StructureError(f"target sheet missing: {sl.name}")
            up.update_source(sl)
            up.update_report(sl)
            up.check_urls(sl)
        charts = up.update_charts()
    except StructureError as e:
        summary.update({"status": "ABORT_STRUCTURE", "message": str(e)})
        Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(a.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        sys.exit(2)

    pkg.set_full_calc_on_load()
    dropped = pkg.drop_calc_chain()
    pkg.save(out)
    write_csv(Path(a.change_log), up.log, LOG_COLUMNS)
    per_ds = {}
    for row in up.log:
        if row["dataset_id"]:
            per_ds.setdefault(row["dataset_id"], {}).setdefault(row["reason"], 0)
            per_ds[row["dataset_id"]][row["reason"]] += 1
    summary.update({
        "status": status, "out": str(out), "change_log": a.change_log, "changes": len(up.log),
        "sheets": up.summary, "charts_updated": charts, "chart_parts_total": len(pkg.chart_parts()),
        "calc_chain_dropped": dropped, "full_calc_on_load": True, "per_dataset_change_counts": per_ds, "issues": up.issues,
        "note": "재계산은 아직 수행되지 않음: verify_workbook.py 로 LibreOffice 재계산·대조 필요",
    })
    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("sheets", "charts_updated")}, ensure_ascii=False, indent=2))
    for name, s in up.summary.items():
        print(f"  [{name}] source last {s['source']['last_date']} (r{s['source']['last_row']}, +{s['source']['new_rows']} rows, revised {s['source']['revised']}, preserved {s['source']['preserved_unverified']})"
              + (f" | report last {s['report'].get('last_date', '')} (r{s['report']['last_row']}, modes {s['report'].get('modes', {})}, repaired {s['report'].get('formula_repaired', 0)})" if "report" in s else "")
              + (f" | URL issues: {s['url_issues']}" if s.get("url_issues") else ""))
    for ch in charts:
        print(f"  chart {ch['part']} [{ch['sheet']}] " + "; ".join(f"{r['kind']}: {r['old']} → {r['new']}" for r in ch["refs"]) + (f" | axis max {ch['axis_max']}" if ch["axis_max"] else ""))


if __name__ == "__main__":
    main()
