#!/usr/bin/env python3
"""Dump the structure of a Weekly workbook and check it against references/layout.json.

Usage:
  python inspect_workbook.py BASE.xlsx --layout ../references/layout.json --json structure.json

Prints a human-readable summary and PASS/WARN/FAIL lines for the layout check. Exit code 1 when
a target sheet, header, start date or chart reference does not match the layout (then adapt a copy
of layout.json before running update_workbook.py). Never modifies the workbook.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gn_common import (NS, Package, chart_axis_scaling, chart_refs, col_to_idx, fmt_date, idx_to_col,  # noqa: E402
                       load_layout, parse_range_ref, sha256_file, split_ref)


def scan_sheet(pkg: Package, name: str) -> dict:
    cells = pkg.cells(name)
    styles = pkg.styles()
    root = pkg.sheet_root(name)
    dim = root.find("m:dimension", NS)
    max_row = max((c.row for c in cells.values()), default=0)
    max_col = max((col_to_idx(c.col) for c in cells.values()), default=0)
    headers = {}
    for ci in range(1, max_col + 1):
        c = cells.get(f"{idx_to_col(ci)}1")
        if c is not None and c.value not in (None, ""):
            headers[idx_to_col(ci)] = c.value
    formulas = [c for c in cells.values() if c.formula is not None or c.shared]
    shared_groups = {c.shared[0] for c in cells.values() if c.shared}
    errors = [c.ref for c in cells.values() if c.error]
    # date-like columns: row 2 is a date (numeric with date-ish format, or parseable text)
    date_cols = []
    for ci in range(1, max_col + 1):
        col = idx_to_col(ci)
        c2 = cells.get(f"{col}2")
        d2 = pkg.cell_date(c2)
        if c2 is None or d2 is None or d2.year < 2000 or d2.year > 2100:
            continue
        fmt = styles.format_code_of(c2.style) if isinstance(c2.value, float) else "text"
        if isinstance(c2.value, float) and not any(k in fmt.lower() for k in ("y", "d", "m")):
            continue
        last_row, gaps, text_dates, formats = 1, [], 0, set()
        r = 2
        while True:
            c = cells.get(f"{col}{r}")
            others = any(cells.get(f"{idx_to_col(ci + k)}{r}") is not None and cells[f"{idx_to_col(ci + k)}{r}"].value not in (None, "") for k in (1, 2, 3))
            if c is None and not others:
                break
            d = pkg.cell_date(c)
            if d is None:
                gaps.append(r)
            else:
                last_row = r
                if isinstance(c.value, str):
                    text_dates += 1
                else:
                    formats.add(styles.format_code_of(c.style))
            r += 1
            if r > max_row + 1:
                break
        date_cols.append({"col": col, "first_date": fmt_date(d2), "last_row": last_row,
                          "last_date": fmt_date(pkg.cell_date(cells.get(f"{col}{last_row}"))),
                          "rows_without_date": gaps, "text_dates": text_dates, "number_formats": sorted(formats)})
    return {"name": name, "part": pkg.sheet_parts[name], "dimension": dim.get("ref") if dim is not None else None,
            "max_row": max_row, "max_col": idx_to_col(max_col) if max_col else None, "headers": headers,
            "formula_cells": len(formulas), "shared_formula_groups": len(shared_groups), "error_cells": errors,
            "date_columns": date_cols}


def scan_charts(pkg: Package) -> list:
    sheet_of = pkg.chart_sheet_map()
    out = []
    for part in pkg.chart_parts():
        root = pkg.xml(part)
        title = "".join(t.text or "" for t in root.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t"))
        series = []
        for ser, kind, ref_el, f_el in chart_refs(root):
            cache = ref_el.find("c:numCache", NS)
            if cache is None:
                cache = ref_el.find("c:strCache", NS)
            pc = cache.find("c:ptCount", NS) if cache is not None else None
            series.append({"kind": kind, "ref_type": ref_el.tag.split("}")[1], "f": f_el.text,
                           "cache_points": int(pc.get("val")) if pc is not None else None,
                           "cache_values": len(cache.findall("c:pt", NS)) if cache is not None else None})
        axes = []
        for ax, sc in chart_axis_scaling(root):
            mn, mx = sc.find("c:min", NS), sc.find("c:max", NS)
            axes.append({"axis": ax.tag.split("}")[1], "min": mn.get("val") if mn is not None else None,
                         "max": mx.get("val") if mx is not None else None})
        out.append({"part": part, "sheet": sheet_of.get(part), "title": title[:60], "series": series, "date_axes": axes})
    return out


def check_layout(pkg: Package, layout, charts: list) -> list:
    lines = []
    ok = True
    for sl in layout.sheets:
        if sl.name not in pkg.sheet_parts:
            lines.append(f"FAIL sheet missing: {sl.name}")
            ok = False
            continue
        cells = pkg.cells(sl.name)
        for col, start, label in ((sl.source_date_col, sl.source_start, "source"), (sl.report_date_col, sl.report_start, "report")):
            d = pkg.cell_date(cells.get(f"{col}2"))
            if d != start:
                lines.append(f"FAIL {sl.name} {label} date col {col}2 = {fmt_date(d) or cells.get(col + '2') and cells[col + '2'].value} (layout expects {fmt_date(start)})")
                ok = False
            else:
                lines.append(f"PASS {sl.name} {label} date col {col} starts {fmt_date(start)}")
        for col, ds in sl.source_cols.items():
            h = cells.get(f"{col}1")
            lines.append(f"{'PASS' if h and h.value else 'WARN'} {sl.name} source {col}1 header = {h.value if h else None} ({ds})")
        for rc in sl.report_cols:
            h = cells.get(f"{rc.col}1")
            lines.append(f"{'PASS' if h and h.value else 'WARN'} {sl.name} report {rc.col}1 header = {h.value if h else None} ({rc.kind} {','.join(rc.inputs)})")
        found = []
        for ch in charts:
            for s in ch["series"]:
                pr = parse_range_ref(s["f"] or "")
                if pr and pr[0] == sl.name and s["kind"] == "cat" and pr[1] == sl.chart_cat_col:
                    found.append((ch["part"], pr[2]))
        if not found:
            lines.append(f"FAIL {sl.name} no chart category reference on column {sl.chart_cat_col}")
            ok = False
        else:
            for part, r1 in sorted(set(found)):
                good = r1 == sl.chart_ref_start_row
                lines.append(f"{'PASS' if good else 'WARN'} {sl.name} chart {part} category ref starts row {r1} (layout {sl.chart_ref_start_row})")
        for cell, ds in sl.url_cells.items():
            c = cells.get(cell)
            lines.append(f"INFO {sl.name} url cell {cell} = {c.value if c else None} (expected metric {layout.metrics[ds]['metric_path']})")
    return lines, ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--layout", help="references/layout.json (enables the layout check)")
    ap.add_argument("--json", help="write full structure JSON here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    pkg = Package(Path(a.xlsx))
    wb = pkg.xml("xl/workbook.xml")
    calc = wb.find("m:calcPr", NS)
    charts = scan_charts(pkg)
    info = {
        "file": str(a.xlsx), "sha256": sha256_file(Path(a.xlsx)), "date1904": pkg.dates.epoch.year == 1904,
        "sheets": [scan_sheet(pkg, n) for n in pkg.sheet_names],
        "charts": charts,
        "chart_count": len(charts),
        "calcPr": dict(calc.attrib) if calc is not None else None,
        "calcChain": "xl/calcChain.xml" in pkg.parts,
        "parts": sorted(pkg.parts),
    }
    lines, ok = ([], True)
    if a.layout:
        layout = load_layout(Path(a.layout))
        lines, ok = check_layout(pkg, layout, charts)
        info["layout_check"] = {"ok": ok, "lines": lines}
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    if not a.quiet:
        print(f"{a.xlsx}\n  sha256 {info['sha256']}\n  sheets {len(info['sheets'])}, charts {len(charts)}, calcChain {info['calcChain']}, calcPr {info['calcPr']}")
        for s in info["sheets"]:
            dc = "; ".join(f"{d['col']}:{d['first_date']}..{d['last_date']}(r{d['last_row']}{', gaps ' + str(d['rows_without_date']) if d['rows_without_date'] else ''}{', text ' + str(d['text_dates']) if d['text_dates'] else ''}, fmt {'/'.join(d['number_formats'])})" for d in s["date_columns"])
            print(f"  [{s['name']}] dim {s['dimension']} formulas {s['formula_cells']} shared {s['shared_formula_groups']} errors {len(s['error_cells'])} | {dc}")
        for ch in charts:
            refs = ", ".join(f"{s['kind']}={s['f']}" for s in ch["series"])
            ax = ", ".join(f"{x['axis']} min={x['min']} max={x['max']}" for x in ch["date_axes"])
            print(f"  chart {ch['part']} on [{ch['sheet']}] '{ch['title']}': {refs} | {ax}")
        for ln in lines:
            print("  " + ln)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
