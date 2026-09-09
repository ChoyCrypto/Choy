#!/usr/bin/env python3
"""Normalise downloaded Glassnode CSVs into data/normalized/normalized.csv (source units).

Usage:
  python normalize_csv.py --manifest RUN/download_manifest.csv --layout ../references/layout.json \
      --out RUN/data/normalized/normalized.csv --transform-log RUN/logs/transform_manifest.csv \
      [--target-date 2026/09/08] [--skip-hash-check]

The manifest is the unit contract: csv_unit + unit_evidence say what the numbers in each file mean.
Conversion factors come from layout.json ("percent->ratio": 0.01 ...). Anything the manifest does
not pin down (unknown dataset, metric_path mismatch, unknown unit) stops the run instead of guessing,
because a silently wrong unit propagates into every chart. Prints a JSON summary on stdout.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gn_common import (NORMALIZED_COLUMNS, common_latest_date, fmt_date, is_finite_number, load_layout,  # noqa: E402
                       parse_date, parse_timestamp_utc, sha256_file, write_csv)

TS_NAMES = {"timestamp", "t", "date", "time", "datetime", "date_utc", "day"}
VAL_NAMES = {"value", "v", "val", "close", "price"}


def pick_columns(header: list, metric_path: str):
    low = [h.strip().lower() for h in header]
    ts = next((i for i, h in enumerate(low) if h in TS_NAMES), None)
    val = next((i for i, h in enumerate(low) if h in VAL_NAMES), None)
    if val is None:
        tail = metric_path.split(".")[-1].lower()
        val = next((i for i, h in enumerate(low) if h == tail or h.replace("_", "") == tail), None)
    if ts is None and len(header) >= 1:
        ts = 0
    if val is None and len(header) == 2:
        val = 1 - ts
    return ts, val


def read_manifest(path: Path) -> list:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    need = {"dataset_id", "file_name", "csv_unit"}
    missing = need - set(rows[0].keys() if rows else [])
    if missing:
        raise SystemExit(f"manifest missing columns: {sorted(missing)}")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True, help="download_manifest.csv (see references/manifest_format.md)")
    ap.add_argument("--csv-dir", help="directory that file_name paths are relative to (default: manifest's directory)")
    ap.add_argument("--layout", required=True)
    ap.add_argument("--out", required=True, help="normalized.csv path")
    ap.add_argument("--transform-log", required=True, help="transform_manifest.csv path")
    ap.add_argument("--target-date", help="override target_date_utc from the manifest (yyyy/mm/dd)")
    ap.add_argument("--skip-hash-check", action="store_true")
    a = ap.parse_args()

    layout = load_layout(Path(a.layout))
    manifest = read_manifest(Path(a.manifest))
    base = Path(a.csv_dir) if a.csv_dir else Path(a.manifest).parent
    problems, transform_rows, out_rows = [], [], []
    summary = {"datasets": {}, "problems": problems}
    run_ids = {r.get("run_id", "") for r in manifest if r.get("run_id")}
    targets = {r.get("target_date_utc", "") for r in manifest if r.get("target_date_utc")}
    target = parse_date(a.target_date) if a.target_date else (parse_date(sorted(targets)[-1]) if targets else None)
    summary["run_id"] = sorted(run_ids)[-1] if run_ids else ""
    summary["target_date"] = fmt_date(target)
    summary["target_date_origin"] = "override" if a.target_date else ("manifest" if targets else "none")

    for row in manifest:
        ds = row["dataset_id"].strip()
        spec = layout.metrics.get(ds)
        entry = {"file": row["file_name"], "status": row.get("status", ""), "csv_unit": row.get("csv_unit", "")}
        summary["datasets"][ds] = entry
        if spec is None:
            problems.append(f"{ds}: dataset_id not in layout.metrics")
            continue
        for k in ("metric_path", "symbol"):
            if row.get(k) and row[k].strip() != spec[k]:
                problems.append(f"{ds}: manifest {k}={row[k]} but layout expects {spec[k]}")
        if row.get("resolution") and row["resolution"].strip() not in ("1d", "24h", "daily"):
            problems.append(f"{ds}: resolution {row['resolution']} is not daily")
        if row.get("status") and row["status"].strip().lower() not in ("downloaded", "ok", "success", "complete", "completed"):
            problems.append(f"{ds}: collection status is '{row['status']}' (not treated as success)")
        path = base / row["file_name"]
        if not path.exists():
            problems.append(f"{ds}: file not found {path}")
            continue
        digest = sha256_file(path)
        entry["sha256"] = digest
        if row.get("sha256") and not a.skip_hash_check and row["sha256"].strip().lower() != digest:
            problems.append(f"{ds}: sha256 mismatch (manifest {row['sha256'][:12]}…, file {digest[:12]}…)")
            continue
        key = f"{row['csv_unit'].strip().lower()}->{spec['source_unit']}"
        factor = layout.unit_factors.get(key)
        if factor is None:
            problems.append(f"{ds}: no conversion for csv_unit '{row['csv_unit']}' -> source unit '{spec['source_unit']}' (add to layout.unit_factors only with evidence)")
            continue
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if not header:
                problems.append(f"{ds}: empty file")
                continue
            ts_i, val_i = pick_columns(header, spec["metric_path"])
            if ts_i is None or val_i is None:
                problems.append(f"{ds}: cannot identify timestamp/value columns in header {header}")
                continue
            entry["columns"] = {"timestamp": header[ts_i], "value": header[val_i]}
            seen, dup_same, conflicts, invalid, values = {}, 0, [], 0, {}
            for rec in reader:
                if len(rec) <= max(ts_i, val_i):
                    invalid += 1
                    continue
                d = parse_timestamp_utc(rec[ts_i])
                raw = rec[val_i].strip()
                if d is None or raw == "" or raw.lower() in ("null", "nan", "none", "na") or not is_finite_number(raw):
                    invalid += 1
                    continue
                v = float(raw) * factor
                if d in seen:
                    if seen[d] == v:
                        dup_same += 1
                    else:
                        conflicts.append((fmt_date(d), seen[d], v))
                    continue
                seen[d] = v
        if conflicts:
            problems.append(f"{ds}: {len(conflicts)} conflicting duplicate dates, e.g. {conflicts[:3]} (resolve before continuing)")
            continue
        dates = sorted(seen)
        if target:
            kept = [d for d in dates if d <= target]
            dropped_after_target = len(dates) - len(kept)
        else:
            kept, dropped_after_target = dates, 0
        for d in kept:
            out_rows.append({"date_utc": fmt_date(d), "dataset_id": ds, "symbol": spec["symbol"], "value": repr(seen[d]),
                             "unit": spec["source_unit"], "source_url": row.get("source_url", ""),
                             "retrieved_at_utc": row.get("retrieved_at_utc", "")})
        entry.update({"rows": len(kept), "first_date": fmt_date(kept[0]) if kept else "", "last_date": fmt_date(kept[-1]) if kept else "",
                      "invalid_rows_dropped": invalid, "duplicate_rows_dropped": dup_same,
                      "rows_after_target_excluded": dropped_after_target, "factor": factor})
        transform_rows.append({"dataset_id": ds, "symbol": spec["symbol"], "metric_path": spec["metric_path"], "file_name": row["file_name"],
                               "sha256": digest, "csv_unit": row["csv_unit"], "source_unit": spec["source_unit"],
                               "conversion": f"value_source = value_csv * {factor}", "unit_evidence": row.get("unit_evidence", ""),
                               "rows": len(kept), "first_date": entry["first_date"], "last_date": entry["last_date"],
                               "invalid_rows_dropped": invalid, "duplicate_rows_dropped": dup_same,
                               "retrieved_at_utc": row.get("retrieved_at_utc", ""), "retrieved_at_note": "" if row.get("retrieved_at_utc") else "수집 시각 미기록"})

    out_rows.sort(key=lambda r: (r["date_utc"], r["dataset_id"]))
    write_csv(Path(a.out), out_rows, NORMALIZED_COLUMNS)
    write_csv(Path(a.transform_log), transform_rows, ["dataset_id", "symbol", "metric_path", "file_name", "sha256", "csv_unit", "source_unit",
                                                      "conversion", "unit_evidence", "rows", "first_date", "last_date", "invalid_rows_dropped",
                                                      "duplicate_rows_dropped", "retrieved_at_utc", "retrieved_at_note"])
    required = layout.raw.get("required_datasets", list(layout.metrics))
    missing = [ds for ds in required if ds not in {r["dataset_id"] for r in out_rows}]
    if missing:
        problems.append(f"required datasets without data: {missing}")
    if target:
        from gn_common import read_normalized
        norm = read_normalized(Path(a.out))
        T = common_latest_date(norm, required, target)
        summary["common_latest_date_T"] = fmt_date(T)
        summary["T_equals_target"] = bool(T and T == target)
    summary["normalized_rows"] = len(out_rows)
    summary["out"] = str(a.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
