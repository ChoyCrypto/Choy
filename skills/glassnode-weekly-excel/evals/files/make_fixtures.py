#!/usr/bin/env python3
"""Build synthetic test fixtures for the glassnode-weekly-excel skill.

Produces (relative to this file's directory):
  base/20260904 디지털자산 Weekly 데이터.xlsx   13 sheets, 12 charts, layout per SKILL spec,
                                              with the known defects listed in references/known_issues.md
  run_20260909/csv/*.csv + download_manifest.csv + collection_report.md   complete run, target 2026/09/08
  run_20260909_draft/...                        skew-6m ends 2026/09/06, BTC 2026/09/01 revised

The fixture is deliberately built with a different code path from the skill scripts
(openpyxl + hand-written XML post-processing) so the evals test the skill, not itself.
"""
import csv
import hashlib
import io
import math
import random
import re
import shutil
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.chart.axis import DateAxis
from openpyxl.chart.series import SeriesLabel, StrRef
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
EPOCH = date(1899, 12, 30)


def serial(d: date) -> int:
    return (d - EPOCH).days


CSV_START = date(2026, 1, 1)
BASE_END = date(2026, 9, 3)      # base workbook data ends here (run on 2026/09/04 KST)
TARGET = date(2026, 9, 8)        # full run target
AXIS_MIN = date(2026, 6, 4)

METRICS = [
    # code, asset, metric_path, csv_unit, source_unit
    ("GN01", "BTC", "market.PriceUsdClose", "usd", "usd"),
    ("GN02", "ETH", "market.PriceUsdClose", "usd", "usd"),
    ("GN03", "BTC", "derivatives.FuturesFundingRatePerpetual", "percent", "ratio"),
    ("GN04", "BTC", "derivatives.FuturesOpenInterestPerpetualSum", "usd", "usd"),
    ("GN05", "BTC", "derivatives.OptionsAtmImpliedVolatility1Month", "percent", "percent"),
    ("GN06", "BTC", "derivatives.OptionsAtmImpliedVolatility3Months", "percent", "percent"),
    ("GN07", "BTC", "derivatives.Options25DeltaSkew1Month", "percent", "ratio"),
    ("GN08", "BTC", "derivatives.Options25DeltaSkew6Months", "percent", "ratio"),
    ("GN09", "BTC", "market.BtcDominance", "percent", "percent"),
]


def daterange(a: date, b: date):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


def gen_series(seed: int):
    """Daily values in SOURCE units for CSV_START..TARGET, keyed by code."""
    rng = random.Random(seed)
    days = list(daterange(CSV_START, TARGET))
    out = {c[0]: {} for c in METRICS}
    btc, eth = 64000.0, 3100.0
    oi = 19.5e9
    iv1, iv3 = 42.0, 45.0
    sk1, sk6 = -0.04, -0.02
    dom = 58.5
    for d in days:
        btc = max(40000.0, btc * (1 + rng.gauss(0, 0.018)))
        eth = max(1500.0, eth * (1 + rng.gauss(0, 0.024)))
        oi = max(8e9, oi * (1 + rng.gauss(0, 0.03)))
        iv1 = min(120.0, max(20.0, iv1 + rng.gauss(0, 1.2)))
        iv3 = min(120.0, max(20.0, iv3 + rng.gauss(0, 0.8)))
        sk1 = max(-0.25, min(0.15, sk1 + rng.gauss(0, 0.006)))
        sk6 = max(-0.25, min(0.15, sk6 + rng.gauss(0, 0.004)))
        dom = max(45.0, min(70.0, dom + rng.gauss(0, 0.25)))
        funding = rng.gauss(0.00006, 0.00004)
        out["GN01"][d] = round(btc, 2)
        out["GN02"][d] = round(eth, 2)
        out["GN03"][d] = round(funding, 8)
        out["GN04"][d] = round(oi, 2)
        out["GN05"][d] = round(iv1, 4)
        out["GN06"][d] = round(iv3, 4)
        out["GN07"][d] = round(sk1, 6)
        out["GN08"][d] = round(sk6, 6)
        out["GN09"][d] = round(dom, 4)
    return out


DATE_FMT = "yyyy/mm/dd"


def build_workbook(S, path: Path):
    wb = Workbook()
    wb.remove(wb.active)

    def put_dates(ws, col, start, end, fmt=DATE_FMT, as_text_from=None):
        r = 2
        for d in daterange(start, end):
            if as_text_from and d >= as_text_from:
                ws.cell(r, col, d.strftime("%Y-%m-%d"))
            else:
                c = ws.cell(r, col, datetime(d.year, d.month, d.day))
                c.number_format = fmt
            r += 1
        return r - 1

    def put_vals(ws, col, start, end, code, fmt=None, scale=1.0):
        r = 2
        for d in daterange(start, end):
            c = ws.cell(r, col, S[code][d] * scale)
            if fmt:
                c.number_format = fmt
            r += 1

    S_EARLY = date(2026, 2, 1)
    S_LATE = date(2026, 2, 15)
    R_START = date(2026, 2, 15)

    def line_chart(ws, title, cat_col, cat_start, series, last_row, anchor, secondary=None,
                   axis_max=True, fmt_primary=None):
        """series: list of (col, name). secondary: list of (col, name) on a second value axis."""
        ch = LineChart()
        ch.title = title
        ch.height, ch.width = 9, 16
        ch.x_axis = DateAxis(crossAx=100)
        ch.x_axis.number_format = "yyyy/mm/dd"
        ch.x_axis.majorTimeUnit = "days"
        ch.x_axis.scaling.min = serial(AXIS_MIN)
        if axis_max:
            ch.x_axis.scaling.max = serial(BASE_END)
        ch.x_axis.delete = False
        ch.y_axis.delete = False
        if fmt_primary:
            ch.y_axis.number_format = fmt_primary
        qs = f"'{ws.title}'"
        for col, name in series:
            ref = Reference(ws, min_col=col, min_row=cat_start, max_row=last_row)
            ch.add_data(ref, titles_from_data=False)
            ch.series[-1].tx = SeriesLabel(strRef=StrRef(f"{qs}!${get_column_letter(col)}$1"))
            ch.series[-1].smooth = False
        ch.set_categories(Reference(ws, min_col=cat_col, min_row=cat_start, max_row=last_row))
        if secondary:
            ch2 = LineChart()
            ch2.x_axis = DateAxis(crossAx=100)
            for col, name in secondary:
                ref = Reference(ws, min_col=col, min_row=cat_start, max_row=last_row)
                ch2.add_data(ref, titles_from_data=False)
                ch2.series[-1].tx = SeriesLabel(strRef=StrRef(f"{qs}!${get_column_letter(col)}$1"))
                ch2.series[-1].smooth = False
            ch2.set_categories(Reference(ws, min_col=cat_col, min_row=cat_start, max_row=last_row))
            ch2.y_axis.axId = 200
            ch2.y_axis.crosses = "max"
            ch2.y_axis.delete = False
            ch += ch2
        ws.add_chart(ch, anchor)

    # ---- 5p) 좌상단 : B date / C BTC / D ETH ; F date / G BTC / H ETH ; chart cat F13
    ws = wb.create_sheet("5p) 좌상단")
    ws["B1"], ws["C1"], ws["D1"] = "날짜", "BTC", "ETH"
    ws["F1"], ws["G1"], ws["H1"] = "날짜", "BTC", "ETH"
    last = put_dates(ws, 2, S_LATE, BASE_END)
    put_vals(ws, 3, S_LATE, BASE_END, "GN01", "#,##0")
    put_vals(ws, 4, S_LATE, BASE_END, "GN02", "#,##0")
    put_dates(ws, 6, R_START, BASE_END)
    put_vals(ws, 7, R_START, BASE_END, "GN01", "#,##0")
    put_vals(ws, 8, R_START, BASE_END, "GN02", "#,##0")
    # defect: 2026/06/04 report values stale (row 111)
    assert ws["F111"].value.date() == date(2026, 6, 4)
    ws["G111"] = round(S["GN01"][date(2026, 6, 4)] * 0.97, 2)
    ws["H111"] = round(S["GN02"][date(2026, 6, 4)] * 1.02, 2)
    line_chart(ws, "BTC·ETH 가격", 6, 13, [(7, "BTC")], last, "J3", secondary=[(8, "ETH")], fmt_primary="#,##0")
    for col, w in (("B", 12), ("F", 12)):
        ws.column_dimensions[col].width = w

    # ---- 6p) 좌상단 : A date / B BTC / C funding ; F date / G BTC / H funding ; chart cat F2 ; J1 URL
    ws = wb.create_sheet("6p) 좌상단")
    ws["A1"], ws["B1"], ws["C1"] = "날짜", "BTC", "펀딩비"
    ws["F1"], ws["G1"], ws["H1"] = "날짜", "BTC", "펀딩비"
    ws["J1"] = "https://studio.glassnode.com/metrics?a=BTC&m=derivatives.FuturesFundingRatePerpetual"
    put_dates(ws, 1, S_EARLY, BASE_END)
    put_vals(ws, 2, S_EARLY, BASE_END, "GN01", "#,##0")
    put_vals(ws, 3, S_EARLY, BASE_END, "GN03", "0.00000%")
    last = put_dates(ws, 6, R_START, BASE_END)
    put_vals(ws, 7, R_START, BASE_END, "GN01", "#,##0")
    put_vals(ws, 8, R_START, BASE_END, "GN03", "0.000%")
    line_chart(ws, "BTC 가격·펀딩비", 6, 2, [(7, "BTC")], last, "J3", secondary=[(8, "펀딩비")], fmt_primary="#,##0")

    # ---- 6p) 우상단 : A date / B OI / C BTC ; G date / H BTC / I OI(÷1e9) ; chart cat G13 ; K2 URL
    ws = wb.create_sheet("6p) 우상단")
    ws["A1"], ws["B1"], ws["C1"] = "날짜", "미결제약정", "BTC"
    ws["G1"], ws["H1"], ws["I1"] = "날짜", "BTC", "미결제약정"
    ws["K1"] = "출처"
    ws["K2"] = "https://studio.glassnode.com/metrics?a=BTC&m=derivatives.FuturesOpenInterestSum"  # defect: not perpetual
    put_dates(ws, 1, S_EARLY, BASE_END)
    put_vals(ws, 2, S_EARLY, BASE_END, "GN04", "#,##0")
    put_vals(ws, 3, S_EARLY, BASE_END, "GN01", "#,##0")
    last = put_dates(ws, 7, R_START, BASE_END)
    r = 2
    for d in daterange(R_START, BASE_END):
        ws.cell(r, 8, f"=C{r + 14}")
        ws.cell(r, 8).number_format = "#,##0"
        if 56 <= r <= 89:  # defect: constants, rounded to 2dp (mismatch vs formula)
            ws.cell(r, 9, round(S["GN04"][d] / 1e9, 2))
        else:
            ws.cell(r, 9, f"=B{r + 14}/1000000000")
        ws.cell(r, 9).number_format = "0.00"
        r += 1
    assert ws["G56"].value.date() == date(2026, 4, 10) and ws["G89"].value.date() == date(2026, 5, 13)
    line_chart(ws, "BTC 가격·무기한 미결제약정(십억 달러)", 7, 13, [(8, "BTC")], last, "M3", secondary=[(9, "OI")], fmt_primary="#,##0")

    # ---- 6p) 좌하단 : A date / B skew1m / C skew6m ; G date / H ×100 / I ×100 ; chart cat G13 ; L1 URL
    ws = wb.create_sheet("6p) 좌하단")
    ws["A1"], ws["B1"], ws["C1"] = "날짜", "스큐 1개월", "스큐 6개월"
    ws["G1"], ws["H1"], ws["I1"] = "날짜", "스큐 1개월", "스큐 6개월"
    ws["L1"] = "https://studio.glassnode.com/metrics?a=BTC&m=derivatives.Options25DeltaSkew1Month"
    put_dates(ws, 1, S_EARLY, BASE_END)
    put_vals(ws, 2, S_EARLY, BASE_END, "GN07", "0.00000")
    put_vals(ws, 3, S_EARLY, BASE_END, "GN08", "0.00000")
    last = put_dates(ws, 7, R_START, BASE_END)
    r = 2
    for d in daterange(R_START, BASE_END):
        ws.cell(r, 8, f"=B{r + 14}*100").number_format = "0.00"
        ws.cell(r, 9, f"=C{r + 14}*100").number_format = "0.00"
        r += 1
    assert last == 202
    ws["A216"] = None  # defect: date missing on the last source row (2026/09/03)
    line_chart(ws, "BTC 옵션 25델타 스큐(%)", 7, 13, [(8, "1개월"), (9, "6개월")], last, "L3", axis_max=False)

    # ---- 6p) 우하단 : A date / B IV1m / C IV3m ; E date / F / G ; chart cat E13
    ws = wb.create_sheet("6p) 우하단")
    ws["A1"], ws["B1"], ws["C1"] = "날짜", "IV 1개월", "IV 3개월"
    ws["E1"], ws["F1"], ws["G1"] = "날짜", "IV 1개월", "IV 3개월"
    put_dates(ws, 1, S_EARLY, BASE_END, fmt="m/d/yyyy")
    put_vals(ws, 2, S_EARLY, BASE_END, "GN05", "0.00")
    put_vals(ws, 3, S_EARLY, BASE_END, "GN06", "0.00")
    last = put_dates(ws, 5, R_START, BASE_END, fmt="m/d/yyyy")
    put_vals(ws, 6, R_START, BASE_END, "GN05", "0.00")
    put_vals(ws, 7, R_START, BASE_END, "GN06", "0.00")
    line_chart(ws, "BTC ATM 내재변동성(%)", 5, 13, [(6, "1개월"), (7, "3개월")], last, "I3")

    # ---- 7p) 좌상단 : B date / C dominance (shared) ; chart cat B13
    ws = wb.create_sheet("7p) 좌상단")
    ws["B1"], ws["C1"] = "날짜", "도미넌스"
    last = put_dates(ws, 2, S_LATE, BASE_END, as_text_from=date(2026, 8, 25))  # defect: text dates at tail
    put_vals(ws, 3, S_LATE, BASE_END, "GN09", "0.00")
    line_chart(ws, "BTC 도미넌스(%)", 2, 13, [(3, "도미넌스")], last, "E3")

    # ---- 7p) 좌하단 : A date / B BTC / C ETH ; F date / G ETH/BTC ; chart cat F2
    ws = wb.create_sheet("7p) 좌하단")
    ws["A1"], ws["B1"], ws["C1"] = "날짜", "BTC", "ETH"
    ws["F1"], ws["G1"] = "날짜", "ETH/BTC"
    put_dates(ws, 1, S_EARLY, BASE_END)
    put_vals(ws, 2, S_EARLY, BASE_END, "GN01", "#,##0")
    put_vals(ws, 3, S_EARLY, BASE_END, "GN02", "#,##0")
    last = put_dates(ws, 6, R_START, BASE_END)
    r = 2
    for d in daterange(R_START, BASE_END):
        ws.cell(r, 7, f"=C{r + 14}/B{r + 14}").number_format = "0.0000"
        r += 1
    line_chart(ws, "ETH/BTC", 6, 2, [(7, "ETH/BTC")], last, "I3")

    # ---- out-of-scope sheets (must be preserved byte-for-byte)
    rng = random.Random(7)

    def etf_sheet(name, asset, with_all_missing_row=False, date_mismatch=False):
        ws = wb.create_sheet(name)
        ws["A1"], ws["B1"], ws["C1"], ws["D1"], ws["E1"] = "날짜", "IBIT" if asset == "BTC" else "ETHA", "FBTC" if asset == "BTC" else "FETH", "기타", "합계"
        ws["G1"], ws["H1"] = "보고 날짜", "순유입 합계(백만 달러)"
        r = 2
        for d in daterange(date(2026, 7, 1), BASE_END):
            if d.weekday() >= 5:
                continue
            ws.cell(r, 1, datetime(d.year, d.month, d.day)).number_format = DATE_FMT
            if with_all_missing_row and d == date(2026, 8, 14):
                pass  # all inflows missing -> sum shows 0
            else:
                for c in (2, 3, 4):
                    ws.cell(r, c, round(rng.gauss(30, 80), 1))
            ws.cell(r, 5, f"=SUM(B{r}:D{r})")
            rd = d + timedelta(days=1) if (date_mismatch and d == date(2026, 8, 20)) else d
            ws.cell(r, 7, datetime(rd.year, rd.month, rd.day)).number_format = DATE_FMT
            ws.cell(r, 8, f"=E{r}")
            r += 1
        ch = BarChart()
        ch.title = f"{asset} 현물 ETF 순유입"
        ch.add_data(Reference(ws, min_col=8, min_row=2, max_row=r - 1), titles_from_data=False)
        ch.set_categories(Reference(ws, min_col=7, min_row=2, max_row=r - 1))
        ch.x_axis.delete = False
        ch.y_axis.delete = False
        ws.add_chart(ch, "J3")
        return r - 1

    etf_sheet("8p) BTC ETF", "BTC", date_mismatch=True)
    etf_sheet("8p) ETH ETF", "ETH", with_all_missing_row=True)

    ws = wb.create_sheet("9p) ETF 합계")
    ws["A1"], ws["B1"], ws["C1"] = "주", "BTC ETF", "ETH ETF"
    for i, wk in enumerate(range(1, 10), start=2):
        ws.cell(i, 1, f"2026-W{26 + wk}")
        ws.cell(i, 2, round(rng.gauss(400, 300), 1))
        ws.cell(i, 3, round(rng.gauss(120, 150), 1))
    ch = BarChart()
    ch.add_data(Reference(ws, min_col=2, max_col=3, min_row=1, max_row=10), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=10))
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ws.add_chart(ch, "E3")

    ws = wb.create_sheet("10p) 상관계수")
    ws["A1"], ws["B1"], ws["C1"] = "날짜", "BTC-S&P500", "BTC-금"
    r = 2
    for d in daterange(date(2026, 6, 1), BASE_END):
        ws.cell(r, 1, datetime(d.year, d.month, d.day)).number_format = DATE_FMT
        ws.cell(r, 2, round(rng.uniform(-0.3, 0.8), 3))
        ws.cell(r, 3, round(rng.uniform(-0.3, 0.6), 3))
        r += 1
    ch = LineChart()
    ch.add_data(Reference(ws, min_col=2, max_col=3, min_row=1, max_row=r - 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=r - 1))
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ws.add_chart(ch, "E3")

    ws = wb.create_sheet("11p) TOTAL2")
    ws["A1"], ws["B1"] = "날짜", "TOTAL2(십억 달러)"
    r = 2
    for d in daterange(date(2026, 6, 1), BASE_END):
        ws.cell(r, 1, datetime(d.year, d.month, d.day)).number_format = DATE_FMT
        ws.cell(r, 2, round(rng.uniform(900, 1400), 1))
        r += 1
    ch = LineChart()
    ch.add_data(Reference(ws, min_col=2, min_row=1, max_row=r - 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=r - 1))
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ws.add_chart(ch, "D3")

    ws = wb.create_sheet("12p) TOP 10")
    ws["A1"], ws["B1"], ws["C1"], ws["D1"] = "순위", "자산", "시가총액(십억 달러)", "기준일"
    ws["D2"] = None  # defect: blank base date
    names = ["BTC", "ETH", "USDT", "XRP ", "BNB", "SOL", "usdc", "TRX", "DOGE", "ADA"]  # label defects
    for i, n in enumerate(names, start=1):
        ws.cell(i + 1, 1, i)
        ws.cell(i + 1, 2, n)
        ws.cell(i + 1, 3, round(1300 / i, 1))
    wb.save(path)


# ---------- XML post-processing: shared formulas, cached values, chart caches, calcChain ----------

def _serial_of(v):
    return serial(v.date()) if isinstance(v, datetime) else v


def postprocess(path: Path, S):
    from openpyxl import load_workbook
    wb = load_workbook(path)  # formulas as text
    sheet_names = wb.sheetnames

    # values we can compute ourselves for formula cells
    def computed(ws_name, r, c_letter):
        if ws_name == "6p) 우상단":
            d = date(2026, 2, 15) + timedelta(days=r - 2)
            if c_letter == "H":
                return S["GN01"][d]
            if c_letter == "I":
                return S["GN04"][d] / 1e9
        if ws_name == "6p) 좌하단":
            d = date(2026, 2, 15) + timedelta(days=r - 2)
            return S["GN07"][d] * 100 if c_letter == "H" else S["GN08"][d] * 100
        if ws_name == "7p) 좌하단":
            d = date(2026, 2, 15) + timedelta(days=r - 2)
            return S["GN02"][d] / S["GN01"][d]
        return None

    zin = zipfile.ZipFile(path)
    items = {n: zin.read(n) for n in zin.namelist()}
    zin.close()

    # map sheet name -> xml part
    wbxml = items["xl/workbook.xml"].decode()
    rels = items["xl/_rels/workbook.xml.rels"].decode()
    rid_to_target = dict(re.findall(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rels))
    rid_to_target.update({k: v for v, k in re.findall(r'<Relationship[^>]*Target="([^"]+)"[^>]*Id="([^"]+)"', rels)})
    name_to_part, name_to_sheetid = {}, {}
    for m in re.finditer(r'<sheet [^>]*name="([^"]+)"[^>]*sheetId="(\d+)"[^>]*r:id="([^"]+)"', wbxml):
        name = m.group(1).replace("&amp;", "&")
        t = rid_to_target[m.group(3)]
        name_to_part[name] = "xl/" + t.lstrip("/").replace("xl/", "")
        name_to_sheetid[name] = int(m.group(2))

    calc_entries = []
    for name, part in name_to_part.items():
        xml = items[part].decode()

        def repl(m):
            ref, attrs, formula = m.group(1), m.group(2), m.group(3)
            col = re.match(r"[A-Z]+", ref).group(0)
            row = int(ref[len(col):])
            val = computed(name, row, col)
            calc_entries.append((name_to_sheetid[name], ref))
            vtxt = f"<v>{repr(float(val))}</v>" if val is not None else ""
            return f'<c r="{ref}"{attrs}><f>{formula}</f>{vtxt}</c>'

        xml = re.sub(r'<c r="([A-Z]+\d+)"([^>]*)><f>([^<]*)</f><v\s*/?>(?:</v>)?</c>', repl, xml)
        xml = re.sub(r'<c r="([A-Z]+\d+)"([^>]*)><f>([^<]*)</f></c>', repl, xml)

        # shared formulas on 6p) 좌하단 H2:H201 and I2:I201 (row 202 stays a plain formula)
        if name == "6p) 좌하단":
            for si, col in ((0, "H"), (1, "I")):
                for row in range(2, 202):
                    pat = re.compile(rf'<c r="{col}{row}"([^>]*)><f>([^<]*)</f>')
                    if row == 2:
                        xml = pat.sub(lambda m: f'<c r="{col}{row}"{m.group(1)}><f t="shared" ref="{col}2:{col}201" si="{si}">{m.group(2)}</f>', xml, count=1)
                    else:
                        xml = pat.sub(lambda m: f'<c r="{col}{row}"{m.group(1)}><f t="shared" si="{si}"/>', xml, count=1)
        items[part] = xml.encode()

    # chart caches: fill numCache / strCache from sheet values
    from openpyxl import load_workbook as lw
    wbv = lw(path)  # for constants; formula cells computed via computed()

    def cell_value(sheet, col, row):
        v = wbv[sheet][f"{col}{row}"].value
        if isinstance(v, str) and v.startswith("="):
            return computed(sheet, row, col)
        return _serial_of(v)

    def build_cache(sheet, col, r1, r2):
        vals = [cell_value(sheet, col, r) for r in range(r1, r2 + 1)]
        if any(isinstance(v, str) for v in vals):
            pts = "".join(f'<c:pt idx="{i}"><c:v>{v if not isinstance(v, (int, float)) else v}</c:v></c:pt>' for i, v in enumerate(vals) if v is not None)
            return f'<c:strCache><c:ptCount val="{len(vals)}"/>{pts}</c:strCache>', "str"
        pts = "".join(f'<c:pt idx="{i}"><c:v>{repr(float(v))}</c:v></c:pt>' for i, v in enumerate(vals) if v is not None)
        return f'<c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="{len(vals)}"/>{pts}</c:numCache>', "num"

    for part in list(items):
        if not part.startswith("xl/charts/chart"):
            continue
        xml = items[part].decode()
        # openpyxl writes the chart namespace as default; Excel uses the c: prefix. Normalise to Excel style.
        if 'xmlns="http://schemas.openxmlformats.org/drawingml/2006/chart"' in xml:
            xml = xml.replace('xmlns="http://schemas.openxmlformats.org/drawingml/2006/chart"',
                              'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"')
            xml = re.sub(r"<(/?)(?![a-zA-Z0-9]+:)([A-Za-z][\w]*)", r"<\1c:\2", xml)
            xml = xml.replace("<c:?xml", "<?xml")

        def add_cache(m):
            f = m.group(1)
            mm = re.match(r"'?(.+?)'?!\$([A-Z]+)\$(\d+):\$([A-Z]+)\$(\d+)$", f)
            sheet, col, r1, _, r2 = mm.group(1), mm.group(2), int(mm.group(3)), mm.group(4), int(mm.group(5))
            cache, kind = build_cache(sheet, col, r1, r2)
            return f"<c:numRef><c:f>{f}</c:f>{cache}</c:numRef>" if kind == "num" else f"<c:strRef><c:f>{f}</c:f>{cache}</c:strRef>"

        xml = re.sub(r"<c:numRef><c:f>([^<]+)</c:f></c:numRef>", add_cache, xml)
        # openpyxl emits numRef for categories even when strings exist; fix wrapper for str caches
        xml = xml.replace("<c:numRef><c:strRef>", "<c:strRef>").replace("</c:strRef></c:numRef>", "</c:strRef>")
        items[part] = xml.encode()

    # calcChain like Excel writes
    cc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<calcChain xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    cc += "".join(f'<c r="{ref}" i="{sid}"/>' for sid, ref in calc_entries) + "</calcChain>"
    items["xl/calcChain.xml"] = cc.encode()
    ct = items["[Content_Types].xml"].decode()
    ct = ct.replace("</Types>", '<Override PartName="/xl/calcChain.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.calcChain+xml"/></Types>')
    items["[Content_Types].xml"] = ct.encode()
    rels = items["xl/_rels/workbook.xml.rels"].decode()
    rels = rels.replace("</Relationships>", '<Relationship Id="rIdCalc" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/calcChain" Target="calcChain.xml"/></Relationships>')
    items["xl/_rels/workbook.xml.rels"] = rels.encode()

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in items.items():
            z.writestr(n, b)


# ---------- CSV runs ----------

def csv_value(code, source_value):
    csv_unit = {c[0]: c[3] for c in METRICS}[code]
    src_unit = {c[0]: c[4] for c in METRICS}[code]
    if csv_unit == "percent" and src_unit == "ratio":
        return round(source_value * 100, 6)
    return source_value


def write_run(S, folder: Path, run_id: str, target: date, end_override=None, revisions=None, retrieved="2026/09/09 00:41:17 UTC"):
    end_override = end_override or {}
    revisions = revisions or {}
    csv_dir = folder / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for code, asset, mpath, csv_unit, _ in METRICS:
        end = end_override.get(code, target)
        fname = f"{code}_{asset}_{mpath.split('.')[-1]}_1d.csv"
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["timestamp", "value"])
        for d in daterange(CSV_START, end):
            v = S[code][d]
            v = revisions.get((code, d), v)
            v = csv_value(code, v)
            if code == "GN09":
                ts = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())
            else:
                ts = f"{d.isoformat()}T00:00:00Z"
            w.writerow([ts, v])
        data = buf.getvalue().encode()
        (csv_dir / fname).write_bytes(data)
        evidence = {
            "usd": "Studio 축 라벨 $ 및 값 크기 확인, 미환산",
            "percent": "Studio 화면값과 CSV값 동일(%) 확인, 미환산",
        }[csv_unit]
        rows.append({
            "run_id": run_id, "target_date_utc": target.strftime("%Y/%m/%d"), "dataset_id": code, "symbol": asset,
            "metric_path": mpath, "file_name": f"csv/{fname}", "sha256": hashlib.sha256(data).hexdigest(),
            "csv_unit": csv_unit, "unit_evidence": evidence, "resolution": "1d", "currency": "USD" if csv_unit == "usd" else "",
            "exchange": "aggregated", "source_url": f"https://studio.glassnode.com/metrics?a={asset}&m={mpath}",
            "retrieved_at_utc": retrieved, "status": "downloaded",
            "note": "" if end == target else f"최종 행 {end.strftime('%Y/%m/%d')}, 목표일 데이터 미제공",
        })
    with (folder / "download_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    short = [r for r in rows if r["note"]]
    (folder / "collection_report.md").write_text(
        f"# Glassnode 수집 보고서 ({run_id})\n\n- 목표 기준일: {target.strftime('%Y/%m/%d')} (UTC)\n- 실행 식별자: {run_id}\n"
        f"- 수집 시각: {retrieved}\n- 파일 수: {len(rows)} / 상태: 전부 downloaded\n"
        + ("- 주의: " + "; ".join(f"{r['dataset_id']} {r['note']}" for r in short) + "\n" if short else "- 특이사항 없음\n")
        + "- 환산: 수집 단계에서 단위 환산 없음(csv_unit 참조)\n", encoding="utf-8")


def main():
    S = gen_series(20260909)
    base_dir = HERE / "base"
    base_dir.mkdir(exist_ok=True)
    base = base_dir / "20260904 디지털자산 Weekly 데이터.xlsx"
    build_workbook(S, base)
    postprocess(base, S)
    for d in ("run_20260909", "run_20260909_draft"):
        shutil.rmtree(HERE / d, ignore_errors=True)
    write_run(S, HERE / "run_20260909", "GN-20260909-01", TARGET)
    write_run(S, HERE / "run_20260909_draft", "GN-20260909-02", TARGET,
              end_override={"GN08": date(2026, 9, 6)},
              revisions={("GN01", date(2026, 9, 1)): round(S["GN01"][date(2026, 9, 1)] + 137.25, 2)},
              retrieved="2026/09/09 03:12:44 UTC")
    print("fixtures written under", HERE)


if __name__ == "__main__":
    main()
