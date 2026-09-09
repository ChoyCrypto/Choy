"""Shared helpers for the glassnode-weekly-excel scripts.

Everything here edits the .xlsx *package* (zip of XML parts) directly instead of going through
openpyxl's object model, because openpyxl drops charts, drawings and some styles on load/save.
Only the parts we touch (target sheet XML, chart XML, styles.xml, workbook.xml) are rewritten;
every other part is copied byte-for-byte, which is what makes "out-of-scope sheets unchanged"
verifiable by hashing.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from lxml import etree

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CHART = "http://schemas.openxmlformats.org/drawingml/2006/chart"
NS = {"m": NS_MAIN, "r": NS_REL, "c": NS_CHART, "pr": NS_PKG_REL}

DATE_FMT_EXCEL = "yyyy/mm/dd"
DATE_FMT_PY = "%Y/%m/%d"
TOL_ABS = 1e-12
TOL_REL = 1e-12


# ----------------------------------------------------------------------------- dates

def parse_date(s) -> Optional[date]:
    """Parse the date spellings that show up in CSVs, manifests and workbook text cells."""
    if s is None:
        return None
    if isinstance(s, datetime):
        return s.date()
    if isinstance(s, date):
        return s
    t = str(s).strip()
    if not t:
        return None
    for fmt in ("%Y/%m/%d", "%Y-%m-%d", "%Y.%m.%d", "%Y%m%d", "%m/%d/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            pass
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})[T ]", t)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def parse_timestamp_utc(s) -> Optional[date]:
    """Timestamp -> UTC calendar date. Accepts ISO 8601, 'yyyy-mm-dd', unix seconds or milliseconds."""
    if s is None:
        return None
    t = str(s).strip()
    if not t:
        return None
    if re.fullmatch(r"-?\d+(\.\d+)?", t):
        x = float(t)
        if abs(x) >= 1e11:          # milliseconds
            x /= 1000.0
        return datetime.fromtimestamp(x, tz=timezone.utc).date()
    try:
        iso = t.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc)
        return dt.date()
    except ValueError:
        pass
    return parse_date(t)


def fmt_date(d: Optional[date]) -> str:
    return d.strftime(DATE_FMT_PY) if d else ""


def daterange(a: date, b: date) -> Iterable[date]:
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


class DateSystem:
    def __init__(self, date1904: bool = False):
        self.epoch = date(1904, 1, 1) if date1904 else date(1899, 12, 30)

    def to_serial(self, d: date) -> int:
        return (d - self.epoch).days

    def from_serial(self, x: float) -> Optional[date]:
        if not is_finite_number(x) or x < 1 or x >= 2958466:   # outside Excel's 1900..9999 date range
            return None
        return self.epoch + timedelta(days=int(math.floor(x)))


# ----------------------------------------------------------------------------- numbers

def is_finite_number(v) -> bool:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return False
    return math.isfinite(f)


def close(a: float, b: float, tol_abs: float = TOL_ABS, tol_rel: float = TOL_REL) -> bool:
    return abs(a - b) <= max(tol_abs, abs(b) * tol_rel)


def num_repr(v: float) -> str:
    """Shortest round-trip repr, as Excel-compatible text (no 'e+' surprises for ints)."""
    if float(v).is_integer() and abs(v) < 1e15:
        return str(int(v))
    return repr(float(v))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------------------------------------------------------- cell refs

def col_to_idx(col: str) -> int:
    n = 0
    for ch in col.upper():
        n = n * 26 + (ord(ch) - 64)
    return n


def idx_to_col(i: int) -> str:
    s = ""
    while i > 0:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def split_ref(ref: str) -> Tuple[str, int]:
    m = re.fullmatch(r"\$?([A-Z]+)\$?(\d+)", ref)
    if not m:
        raise ValueError(f"bad cell ref {ref}")
    return m.group(1), int(m.group(2))


def parse_range_ref(f: str) -> Optional[Tuple[str, str, int, str, int]]:
    """'Sheet'!$G$13:$G$202 -> (sheet, col1, row1, col2, row2). Single cells return row1==row2."""
    m = re.fullmatch(r"(?:'((?:[^']|'')+)'|([^!']+))!\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?", f.strip())
    if not m:
        return None
    sheet = (m.group(1) or m.group(2)).replace("''", "'")
    c1, r1 = m.group(3), int(m.group(4))
    c2, r2 = (m.group(5) or c1), int(m.group(6) or r1)
    return sheet, c1, r1, c2, r2


def make_range_ref(sheet: str, col: str, r1: int, r2: int) -> str:
    return f"'{sheet.replace(chr(39), chr(39) * 2)}'!${col}${r1}:${col}${r2}"


# ----------------------------------------------------------------------------- layout

@dataclass
class ReportColumn:
    col: str
    kind: str                 # "copy" | "formula" | "shared_source"
    inputs: List[str]         # dataset ids the value depends on
    template: str = ""        # e.g. "={src:GN04}/1000000000"
    expr: str = ""            # python expression over dataset ids, e.g. "GN04/1e9"


@dataclass
class SheetLayout:
    name: str
    source_date_col: str
    source_start: date
    source_cols: Dict[str, str]              # col -> dataset id
    report_date_col: str
    report_start: date
    report_cols: List[ReportColumn]
    chart_cat_col: str
    chart_ref_start_row: int
    chart_fixed_axis_max: bool
    url_cells: Dict[str, str] = field(default_factory=dict)   # cell -> dataset id
    shared_regions: bool = False              # report region IS the source region

    def source_row(self, d: date) -> int:
        return 2 + (d - self.source_start).days

    def report_row(self, d: date) -> int:
        return 2 + (d - self.report_start).days

    def source_col_of(self, ds: str) -> Optional[str]:
        for c, k in self.source_cols.items():
            if k == ds:
                return c
        return None


@dataclass
class Layout:
    date_format: str
    chart_axis_min: date
    metrics: Dict[str, dict]
    unit_factors: Dict[str, float]
    sheets: List[SheetLayout]
    raw: dict

    def sheet(self, name: str) -> Optional[SheetLayout]:
        for s in self.sheets:
            if s.name == name:
                return s
        return None

    @property
    def target_names(self) -> List[str]:
        return [s.name for s in self.sheets]


def load_layout(path: Path) -> Layout:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    sheets = []
    for s in raw["sheets"]:
        rc = []
        for col, spec in s["report"]["columns"].items():
            rc.append(ReportColumn(col=col, kind=spec["kind"], inputs=list(spec.get("inputs", [])),
                                   template=spec.get("template", ""), expr=spec.get("expr", "")))
        sheets.append(SheetLayout(
            name=s["name"],
            source_date_col=s["source"]["date_col"], source_start=parse_date(s["source"]["start"]),
            source_cols=dict(s["source"]["columns"]),
            report_date_col=s["report"]["date_col"], report_start=parse_date(s["report"]["start"]),
            report_cols=rc,
            chart_cat_col=s["chart"]["cat_col"], chart_ref_start_row=int(s["chart"]["ref_start_row"]),
            chart_fixed_axis_max=bool(s["chart"].get("fixed_axis_max", True)),
            url_cells=dict(s.get("url_cells", {})),
            shared_regions=bool(s["report"].get("same_as_source", False)),
        ))
    return Layout(date_format=raw.get("date_format", DATE_FMT_EXCEL), chart_axis_min=parse_date(raw["chart_axis_min"]),
                  metrics=raw["metrics"], unit_factors=raw["unit_factors"], sheets=sheets, raw=raw)


def eval_expr(expr: str, values: Dict[str, float]) -> Optional[float]:
    """Evaluate a tiny arithmetic expression over dataset ids ('GN02/GN01', 'GN04/1e9')."""
    if not re.fullmatch(r"[A-Za-z0-9_+\-*/(). e]+", expr):
        raise ValueError(f"unsafe expr {expr}")
    names = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr)) - {"e"}
    env = {}
    for n in names:
        v = values.get(n)
        if v is None or not is_finite_number(v):
            return None
        env[n] = float(v)
    try:
        out = eval(expr, {"__builtins__": {}}, env)  # noqa: S307 - expression validated above
    except ZeroDivisionError:
        return None
    return float(out) if is_finite_number(out) else None


# ----------------------------------------------------------------------------- normalized data

NORMALIZED_COLUMNS = ["date_utc", "dataset_id", "symbol", "value", "unit", "source_url", "retrieved_at_utc"]


def read_normalized(path: Path) -> Dict[Tuple[str, date], dict]:
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            d = parse_date(row["date_utc"])
            if d is None or not is_finite_number(row["value"]):
                continue
            row["value"] = float(row["value"])
            out[(row["dataset_id"], d)] = row
    return out


def common_latest_date(norm: Dict[Tuple[str, date], dict], dataset_ids: List[str], target: date) -> Optional[date]:
    """Latest date <= target on which every required dataset has a finite value (the 'T' of the spec)."""
    per = {ds: {d for (k, d) in norm if k == ds} for ds in dataset_ids}
    if any(not s for s in per.values()):
        return None
    cands = set.intersection(*per.values())
    cands = {d for d in cands if d <= target}
    return max(cands) if cands else None


# ----------------------------------------------------------------------------- xlsx package

@dataclass
class Cell:
    ref: str
    col: str
    row: int
    el: etree._Element
    value: object            # float | str | None
    formula: Optional[str]   # formula text if a formula cell (resolved for shared followers when possible)
    shared: Optional[Tuple[str, bool]]  # (si, is_master)
    style: Optional[str]
    type: Optional[str]
    error: bool = False


class Package:
    """An .xlsx opened as a dict of parts. Call save() to write a new file with only edited parts changed."""

    def __init__(self, path: Path):
        self.path = Path(path)
        with zipfile.ZipFile(self.path) as z:
            self.infos = z.infolist()
            self.parts: Dict[str, bytes] = {i.filename: z.read(i.filename) for i in self.infos}
        self.dirty: set = set()
        self._wb = etree.fromstring(self.parts["xl/workbook.xml"])
        self._wb_rels = etree.fromstring(self.parts["xl/_rels/workbook.xml.rels"])
        pr = self._wb.find("m:workbookPr", NS)
        self.dates = DateSystem(pr is not None and pr.get("date1904") in ("1", "true"))
        self.sheet_parts: Dict[str, str] = {}
        self.sheet_ids: Dict[str, int] = {}
        rid_target = {r.get("Id"): r.get("Target") for r in self._wb_rels}
        for i, sh in enumerate(self._wb.find("m:sheets", NS)):
            name = sh.get("name")
            tgt = rid_target[sh.get(f"{{{NS_REL}}}id")]
            self.sheet_parts[name] = self._abs("xl/", tgt)
            self.sheet_ids[name] = i + 1
        self.shared_strings = self._read_shared_strings()
        self._styles = None
        self._xml_cache: Dict[str, etree._Element] = {}

    @staticmethod
    def _abs(base: str, target: str) -> str:
        if target.startswith("/"):
            return target.lstrip("/")
        return base + target

    @property
    def sheet_names(self) -> List[str]:
        return list(self.sheet_parts)

    def xml(self, part: str) -> etree._Element:
        if part not in self._xml_cache:
            self._xml_cache[part] = etree.fromstring(self.parts[part])
        return self._xml_cache[part]

    def mark(self, part: str):
        self.dirty.add(part)

    def _read_shared_strings(self) -> List[str]:
        p = "xl/sharedStrings.xml"
        if p not in self.parts:
            return []
        root = etree.fromstring(self.parts[p])
        out = []
        for si in root.findall("m:si", NS):
            out.append("".join(t.text or "" for t in si.iter(f"{{{NS_MAIN}}}t")))
        return out

    # ---- charts
    def chart_parts(self) -> List[str]:
        return sorted(p for p in self.parts if re.fullmatch(r"xl/charts/chart\d+\.xml", p))

    def chart_sheet_map(self) -> Dict[str, str]:
        """chart part -> sheet name (via sheet rels -> drawing rels)."""
        out = {}
        for name, spart in self.sheet_parts.items():
            rels_part = spart.replace("worksheets/", "worksheets/_rels/") + ".rels"
            if rels_part not in self.parts:
                continue
            for r in etree.fromstring(self.parts[rels_part]):
                if r.get("Type", "").endswith("/drawing"):
                    dpart = self._abs("xl/", r.get("Target").replace("../", ""))
                    drels = dpart.replace("drawings/", "drawings/_rels/") + ".rels"
                    if drels not in self.parts:
                        continue
                    for rr in etree.fromstring(self.parts[drels]):
                        if rr.get("Type", "").endswith("/chart"):
                            out[self._abs("xl/", rr.get("Target").replace("../", ""))] = name
        return out

    # ---- sheets
    def sheet_root(self, name: str) -> etree._Element:
        return self.xml(self.sheet_parts[name])

    def cells(self, name: str) -> Dict[str, Cell]:
        """All cells of a sheet, keyed by ref. Shared-formula followers get their formula translated."""
        root = self.sheet_root(name)
        out: Dict[str, Cell] = {}
        masters: Dict[str, Tuple[str, str]] = {}
        for row in root.find("m:sheetData", NS):
            for c in row:
                ref = c.get("r")
                col, r = split_ref(ref)
                t = c.get("t")
                f_el = c.find("m:f", NS)
                v_el = c.find("m:v", NS)
                value = None
                err = False
                if t == "s" and v_el is not None and v_el.text is not None:
                    value = self.shared_strings[int(v_el.text)]
                elif t == "inlineStr":
                    is_el = c.find("m:is", NS)
                    value = "".join(x.text or "" for x in is_el.iter(f"{{{NS_MAIN}}}t")) if is_el is not None else ""
                elif t == "str":
                    value = v_el.text if v_el is not None else None
                elif t == "b":
                    value = bool(int(v_el.text)) if v_el is not None and v_el.text else None
                elif t == "e":
                    value = v_el.text if v_el is not None else None
                    err = True
                elif v_el is not None and v_el.text not in (None, ""):
                    try:
                        value = float(v_el.text)
                    except ValueError:
                        value = v_el.text
                formula, shared = None, None
                if f_el is not None:
                    if f_el.get("t") == "shared":
                        si = f_el.get("si")
                        if f_el.text:
                            masters[si] = (ref, f_el.text)
                            formula, shared = f_el.text, (si, True)
                        else:
                            formula, shared = None, (si, False)
                    else:
                        formula = f_el.text or ""
                out[ref] = Cell(ref, col, r, c, value, formula, shared, c.get("s"), t, err)
        if masters:
            from openpyxl.formula.translate import Translator
            for cell in out.values():
                if cell.shared and not cell.shared[1] and cell.shared[0] in masters:
                    mref, mf = masters[cell.shared[0]]
                    try:
                        cell.formula = Translator("=" + mf, origin=mref).translate_formula(cell.ref)[1:]
                    except Exception:
                        cell.formula = None
        return out

    def cell_date(self, cell: Optional[Cell]) -> Optional[date]:
        if cell is None or cell.value is None or cell.error:
            return None
        if isinstance(cell.value, float):
            return self.dates.from_serial(cell.value)
        if isinstance(cell.value, str):
            return parse_date(cell.value)
        return None

    # ---- styles
    def styles(self):
        if self._styles is None:
            self._styles = Styles(self)
        return self._styles

    # ---- write helpers
    def _row_el(self, root, r: int) -> etree._Element:
        sd = root.find("m:sheetData", NS)
        rows = sd.findall("m:row", NS)
        for i, row in enumerate(rows):
            rn = int(row.get("r"))
            if rn == r:
                return row
            if rn > r:
                new = etree.Element(f"{{{NS_MAIN}}}row", r=str(r))
                row.addprevious(new)
                return new
        new = etree.SubElement(sd, f"{{{NS_MAIN}}}row", r=str(r))
        return new

    def cell_el(self, name: str, ref: str, create: bool = True) -> Optional[etree._Element]:
        root = self.sheet_root(name)
        col, r = split_ref(ref)
        row = self._row_el(root, r)
        ci = col_to_idx(col)
        for c in row:
            cc, _ = split_ref(c.get("r"))
            if cc == col:
                return c
            if col_to_idx(cc) > ci:
                if not create:
                    return None
                new = etree.Element(f"{{{NS_MAIN}}}c", r=ref)
                c.addprevious(new)
                return new
        if not create:
            return None
        return etree.SubElement(row, f"{{{NS_MAIN}}}c", r=ref)

    @staticmethod
    def _clear(c: etree._Element):
        for ch in list(c):
            c.remove(ch)
        if "t" in c.attrib:
            del c.attrib["t"]

    def write_number(self, name: str, ref: str, value: float, style: Optional[str] = None):
        c = self.cell_el(name, ref)
        self._clear(c)
        etree.SubElement(c, f"{{{NS_MAIN}}}v").text = num_repr(value)
        if style is not None:
            c.set("s", style)
        self.mark(self.sheet_parts[name])

    def write_formula(self, name: str, ref: str, formula: str, cached: Optional[float], style: Optional[str] = None):
        c = self.cell_el(name, ref)
        self._clear(c)
        etree.SubElement(c, f"{{{NS_MAIN}}}f").text = formula.lstrip("=")
        if cached is not None:
            etree.SubElement(c, f"{{{NS_MAIN}}}v").text = num_repr(cached)
        if style is not None:
            c.set("s", style)
        self.mark(self.sheet_parts[name])

    def write_string(self, name: str, ref: str, text: str, style: Optional[str] = None):
        """Write a text cell as an inline string (keeps sharedStrings.xml untouched)."""
        c = self.cell_el(name, ref)
        self._clear(c)
        c.set("t", "inlineStr")
        is_el = etree.SubElement(c, f"{{{NS_MAIN}}}is")
        etree.SubElement(is_el, f"{{{NS_MAIN}}}t").text = text
        if style is not None:
            c.set("s", style)
        self.mark(self.sheet_parts[name])

    def set_cached_value(self, name: str, ref: str, cached: Optional[float]):
        """Refresh only the cached <v> of an existing formula cell (formula text untouched)."""
        c = self.cell_el(name, ref, create=False)
        if c is None:
            return
        v = c.find("m:v", NS)
        if cached is None:
            if v is not None:
                c.remove(v)
            return
        if v is None:
            v = etree.SubElement(c, f"{{{NS_MAIN}}}v")
        if c.get("t") in ("str", "s", "e", "b"):
            del c.attrib["t"]
        v.text = num_repr(cached)
        self.mark(self.sheet_parts[name])

    def set_style(self, name: str, ref: str, style: str):
        c = self.cell_el(name, ref)
        c.set("s", style)
        self.mark(self.sheet_parts[name])

    def update_dimension(self, name: str):
        root = self.sheet_root(name)
        sd = root.find("m:sheetData", NS)
        max_r, max_c = 0, 0
        for row in sd:
            for c in row:
                col, r = split_ref(c.get("r"))
                max_r, max_c = max(max_r, r), max(max_c, col_to_idx(col))
        dim = root.find("m:dimension", NS)
        if dim is not None and max_r:
            dim.set("ref", f"A1:{idx_to_col(max_c)}{max_r}")
        # rows: keep spans consistent (optional attr; drop on rows we touched if inconsistent)
        for row in sd:
            if row.get("spans"):
                cols = [col_to_idx(split_ref(c.get("r"))[0]) for c in row]
                if cols:
                    row.set("spans", f"{min(cols)}:{max(cols)}")
        self.mark(self.sheet_parts[name])

    def set_full_calc_on_load(self):
        cp = self._wb.find("m:calcPr", NS)
        if cp is None:
            cp = etree.SubElement(self._wb, f"{{{NS_MAIN}}}calcPr")
        cp.set("fullCalcOnLoad", "1")
        self.parts["xl/workbook.xml"] = etree.tostring(self._wb, xml_declaration=True, encoding="UTF-8", standalone=True)
        self.dirty.add("xl/workbook.xml")

    def drop_calc_chain(self) -> bool:
        """Remove calcChain.xml (Excel rebuilds it). Needed whenever formula cells are added/removed."""
        if "xl/calcChain.xml" not in self.parts:
            return False
        del self.parts["xl/calcChain.xml"]
        ct = etree.fromstring(self.parts["[Content_Types].xml"])
        for o in list(ct):
            if o.get("PartName") == "/xl/calcChain.xml":
                ct.remove(o)
        self.parts["[Content_Types].xml"] = etree.tostring(ct, xml_declaration=True, encoding="UTF-8", standalone=True)
        for r in list(self._wb_rels):
            if r.get("Type", "").endswith("/calcChain"):
                self._wb_rels.remove(r)
        self.parts["xl/_rels/workbook.xml.rels"] = etree.tostring(self._wb_rels, xml_declaration=True, encoding="UTF-8", standalone=True)
        self.dirty.update({"[Content_Types].xml", "xl/_rels/workbook.xml.rels"})
        return True

    def save(self, out: Path):
        for part in list(self.dirty):
            if part in self._xml_cache:
                self.parts[part] = etree.tostring(self._xml_cache[part], xml_declaration=True, encoding="UTF-8", standalone=True)
        if self._styles is not None and self._styles.dirty:
            self.parts["xl/styles.xml"] = self._styles.serialize()
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            written = set()
            for info in self.infos:
                if info.filename not in self.parts:
                    continue
                zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = info.external_attr
                z.writestr(zi, self.parts[info.filename])
                written.add(info.filename)
            for n, b in self.parts.items():
                if n not in written:
                    z.writestr(n, b)


class Styles:
    """Minimal styles.xml editor: find/create a cellXfs entry with a given number format,
    cloning every other attribute (font, fill, border, alignment) from an existing xf."""

    def __init__(self, pkg: Package):
        self.pkg = pkg
        self.root = etree.fromstring(pkg.parts["xl/styles.xml"])
        self.dirty = False
        self._cache: Dict[Tuple[Optional[str], str], str] = {}

    def _numfmt_id(self, code: str) -> int:
        builtin = {"General": 0, "0": 1, "0.00": 2, "#,##0": 3, "#,##0.00": 4, "0%": 9, "0.00%": 10, "m/d/yyyy": 14, "mm-dd-yy": 14}
        if code in builtin:
            return builtin[code]
        nf = self.root.find("m:numFmts", NS)
        if nf is None:
            nf = etree.Element(f"{{{NS_MAIN}}}numFmts", count="0")
            self.root.insert(0, nf)
        for n in nf:
            if n.get("formatCode") == code:
                return int(n.get("numFmtId"))
        nid = max([163] + [int(n.get("numFmtId")) for n in nf]) + 1
        etree.SubElement(nf, f"{{{NS_MAIN}}}numFmt", numFmtId=str(nid), formatCode=code)
        nf.set("count", str(len(nf)))
        self.dirty = True
        return nid

    def format_code_of(self, style: Optional[str]) -> str:
        xfs = self.root.find("m:cellXfs", NS)
        xf = xfs[int(style or 0)]
        nid = int(xf.get("numFmtId", "0"))
        nf = self.root.find("m:numFmts", NS)
        if nf is not None:
            for n in nf:
                if int(n.get("numFmtId")) == nid:
                    return n.get("formatCode")
        rev = {0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%", 14: "m/d/yyyy", 22: "m/d/yyyy h:mm"}
        return rev.get(nid, f"builtin:{nid}")

    def with_format(self, base_style: Optional[str], code: str) -> str:
        key = (base_style, code)
        if key in self._cache:
            return self._cache[key]
        nid = self._numfmt_id(code)
        xfs = self.root.find("m:cellXfs", NS)
        base = xfs[int(base_style or 0)]
        if int(base.get("numFmtId", "0")) == nid:
            self._cache[key] = base_style or "0"
            return self._cache[key]
        for i, xf in enumerate(xfs):
            same = all(xf.get(a) == base.get(a) for a in ("fontId", "fillId", "borderId", "xfId"))
            if same and int(xf.get("numFmtId", "0")) == nid and len(xf) == len(base):
                self._cache[key] = str(i)
                return str(i)
        new = etree.fromstring(etree.tostring(base))
        new.set("numFmtId", str(nid))
        new.set("applyNumberFormat", "1")
        xfs.append(new)
        xfs.set("count", str(len(xfs)))
        self.dirty = True
        self._cache[key] = str(len(xfs) - 1)
        return self._cache[key]

    def serialize(self) -> bytes:
        return etree.tostring(self.root, xml_declaration=True, encoding="UTF-8", standalone=True)


# ----------------------------------------------------------------------------- chart helpers

def chart_refs(chart_root: etree._Element):
    """Yield (ser_el, kind, ref_el, f_el) for every numRef/strRef under a series (cat/val/xVal/yVal)."""
    for ser in chart_root.iter(f"{{{NS_CHART}}}ser"):
        for kind in ("cat", "val", "xVal", "yVal"):
            k = ser.find(f"c:{kind}", NS)
            if k is None:
                continue
            for ref in k:
                f_el = ref.find("c:f", NS)
                if f_el is not None:
                    yield ser, kind, ref, f_el


def chart_axis_scaling(chart_root: etree._Element):
    """Yield (axis_el, scaling_el) for date/category axes."""
    for tag in ("dateAx", "catAx"):
        for ax in chart_root.iter(f"{{{NS_CHART}}}{tag}"):
            sc = ax.find("c:scaling", NS)
            if sc is not None:
                yield ax, sc


def set_ref_cache(ref_el: etree._Element, values: List[Optional[object]], numeric: bool, format_code: str = "General"):
    """Rewrite the numCache/strCache under a numRef/strRef so it mirrors the sheet values."""
    for ch in list(ref_el):
        if ch.tag != f"{{{NS_CHART}}}f":
            ref_el.remove(ch)
    if numeric:
        cache = etree.SubElement(ref_el, f"{{{NS_CHART}}}numCache")
        etree.SubElement(cache, f"{{{NS_CHART}}}formatCode").text = format_code
    else:
        cache = etree.SubElement(ref_el, f"{{{NS_CHART}}}strCache")
    etree.SubElement(cache, f"{{{NS_CHART}}}ptCount", val=str(len(values)))
    for i, v in enumerate(values):
        if v is None:
            continue
        pt = etree.SubElement(cache, f"{{{NS_CHART}}}pt", idx=str(i))
        etree.SubElement(pt, f"{{{NS_CHART}}}v").text = num_repr(v) if numeric else str(v)


def write_csv(path: Path, rows: List[dict], columns: List[str]):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in columns})


def find_soffice() -> Optional[str]:
    import shutil
    for n in ("soffice", "libreoffice"):
        p = shutil.which(n)
        if p:
            return p
    return None


def recalc_with_libreoffice(xlsx: Path, out_dir: Path, timeout: int = 300) -> Optional[Path]:
    """Recalculate a *copy* through LibreOffice headless; returns the recalculated copy or None."""
    import shutil
    import subprocess
    soffice = find_soffice()
    if not soffice:
        return None
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_in = out_dir / "recalc_input.xlsx"
    shutil.copy(xlsx, tmp_in)
    profile = out_dir / "lo_profile"
    cmd = [soffice, "--headless", "--norestore", f"-env:UserInstallation={profile.resolve().as_uri()}",
           "--convert-to", "xlsx", "--outdir", str(out_dir / "recalc"), str(tmp_in)]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=timeout)
    except Exception:
        return None
    out = out_dir / "recalc" / "recalc_input.xlsx"
    return out if out.exists() else None


def render_with_libreoffice(xlsx: Path, out_dir: Path, timeout: int = 300) -> List[Path]:
    """Export the workbook to PDF then PNG pages (needs pymupdf). Returns PNG paths (may be empty)."""
    import shutil
    import subprocess
    soffice = find_soffice()
    if not soffice:
        return []
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_in = out_dir / "render_input.xlsx"
    shutil.copy(xlsx, tmp_in)
    profile = out_dir / "lo_profile"
    # SinglePageSheets: one PDF page per sheet, so every chart is visible next to its table
    pdf_filter = 'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}'
    cmd = [soffice, "--headless", "--norestore", f"-env:UserInstallation={profile.resolve().as_uri()}",
           "--convert-to", pdf_filter, "--outdir", str(out_dir), str(tmp_in)]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=timeout)
    except Exception:
        return []
    pdf = out_dir / "render_input.pdf"
    if not pdf.exists():
        return []
    try:
        import fitz  # pymupdf
    except ImportError:
        return [pdf]
    pngs = []
    doc = fitz.open(pdf)
    for i, page in enumerate(doc):
        p = out_dir / f"page_{i + 1:03d}.png"
        page.get_pixmap(dpi=110).save(p)
        pngs.append(p)
    return pngs
