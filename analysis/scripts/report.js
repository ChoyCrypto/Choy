/**
 * 스테이블코인 아비트라지 분석 리포트 (Word .docx) 생성기.
 * 입력: analysis/data/results.json, analysis/charts/*.png
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, ImageRun,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, TableOfContents,
  PageBreak, Header, Footer, PageNumber, LevelFormat, convertInchesToTwip,
} = require("docx");

const BASE = path.join(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(BASE, "data", "results.json"), "utf8"));

const FONT = "맑은 고딕";
const ACCENT = "1F5FA8";
const INK = "111111";
const INK2 = "4A4A4A";
const RULE = "D8D7D3";
const HEAD_BG = "EEF3FA";
const ALT_BG = "F7F7F5";

const CONTENT_W = convertInchesToTwip(6.3);          // A4 - 좌우 여백
const f = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "—" : Number(v).toFixed(d));
const sg = (v, d = 1) => (v === null || v === undefined ? "—" : (v >= 0 ? "+" : "") + Number(v).toFixed(d));

/* ------------------------------------------------------------------ 텍스트 */
const P = (text, o = {}) => new Paragraph({
  alignment: o.align, spacing: { before: o.before ?? 0, after: o.after ?? 140, line: 300 },
  indent: o.indent, border: o.border,
  children: (Array.isArray(text) ? text : [{ t: text }]).map((r) => new TextRun({
    text: r.t, bold: r.b || o.bold, italics: r.i || o.italics,
    color: r.color || o.color || INK, size: o.size ?? 20, font: FONT,
  })),
});

const H1 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_1, spacing: { before: 380, after: 200 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: ACCENT, space: 6 } },
  children: [new TextRun({ text, bold: true, size: 28, color: ACCENT, font: FONT })],
});

const H2 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_2, spacing: { before: 280, after: 140 },
  children: [new TextRun({ text, bold: true, size: 23, color: INK, font: FONT })],
});

const H3 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_3, spacing: { before: 200, after: 110 },
  children: [new TextRun({ text, bold: true, size: 21, color: INK2, font: FONT })],
});

const BUL = (text, lvl = 0) => new Paragraph({
  numbering: { reference: "bullets", level: lvl },
  spacing: { after: 90, line: 300 },
  children: (Array.isArray(text) ? text : [{ t: text }]).map((r) => new TextRun({
    text: r.t, bold: r.b, color: r.color || INK, size: 20, font: FONT,
  })),
});

/** 강조 박스 */
const CALLOUT = (title, lines) => new Table({
  width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [CONTENT_W],
  borders: {
    top: { style: BorderStyle.SINGLE, size: 2, color: RULE },
    bottom: { style: BorderStyle.SINGLE, size: 2, color: RULE },
    left: { style: BorderStyle.SINGLE, size: 18, color: ACCENT },
    right: { style: BorderStyle.SINGLE, size: 2, color: RULE },
    insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE },
  },
  rows: [new TableRow({
    children: [new TableCell({
      width: { size: CONTENT_W, type: WidthType.DXA },
      shading: { type: ShadingType.CLEAR, fill: HEAD_BG },
      margins: { top: 160, bottom: 160, left: 200, right: 200 },
      children: [
        P([{ t: title, b: true, color: ACCENT }], { after: 90, size: 20 }),
        ...lines.map((l, i) => P(l, { after: i === lines.length - 1 ? 0 : 80, size: 19, color: INK })),
      ],
    })],
  })],
});

/* -------------------------------------------------------------------- 이미지 */
function pngSize(file) {                      // PNG IHDR에서 픽셀 크기 읽기
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function FIG(name, caption, widthIn = 6.25) {
  const file = path.join(BASE, "charts", name);
  const { w, h } = pngSize(file);
  const px = Math.round(widthIn * 96);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 160, after: 60 },
      children: [new ImageRun({
        type: "png", data: fs.readFileSync(file),
        transformation: { width: px, height: Math.round((h / w) * px) },
      })],
    }),
    P(caption, { align: AlignmentType.CENTER, size: 17, color: INK2, after: 220 }),
  ];
}

/* --------------------------------------------------------------------- 표 */
function TBL(headers, rows, widthsIn, opts = {}) {
  const cols = widthsIn.map((x) => Math.round(convertInchesToTwip(x)));
  const total = cols.reduce((a, b) => a + b, 0);
  const cell = (txt, i, o = {}) => new TableCell({
    width: { size: cols[i], type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: o.fill || "FFFFFF" },
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    children: [new Paragraph({
      alignment: o.align, spacing: { after: 0, line: 260 },
      children: [new TextRun({
        text: String(txt), bold: o.bold, size: o.size ?? 18,
        color: o.color || INK, font: FONT,
      })],
    })],
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: cols,
    borders: {
      top: { style: BorderStyle.SINGLE, size: 6, color: ACCENT },
      bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT },
      left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: RULE },
      insideVertical: { style: BorderStyle.NONE },
    },
    rows: [
      new TableRow({
        tableHeader: true,
        children: headers.map((hd, i) => cell(hd, i, {
          bold: true, fill: HEAD_BG, color: ACCENT,
          align: i === 0 ? undefined : AlignmentType.RIGHT,
        })),
      }),
      ...rows.map((r, ri) => new TableRow({
        children: r.map((c, i) => cell(c, i, {
          fill: ri % 2 ? ALT_BG : "FFFFFF",
          align: i === 0 ? undefined : (opts.leftAll ? undefined : AlignmentType.RIGHT),
          bold: opts.boldRows && opts.boldRows.includes(ri),
        })),
      })),
    ],
  });
}

const CAP = (t) => P(t, { size: 18, color: INK2, after: 70, bold: true });
const SRC = (t) => P(t, { size: 16, color: INK2, after: 220, italics: true });

/* ================================================================== 본문 */
const W = R.window;
const B = R.basis_consensus;
const BR = R.basis_consensus_raw;
const EL = R.eurc_leg;
const UL = R.usd_consensus_leg;
const TH = R.thresholds;
const BT = R.backtest;
const legs = R.usd_legs;
const pairs = R.basis_by_pair;

const body = [];
const add = (...x) => x.forEach((e) => body.push(e));

/* ---------------------------------------------------------------- 표지 */
add(
  new Paragraph({ spacing: { before: 2200, after: 0 }, children: [] }),
  P("데이터 분석 리포트", { color: ACCENT, bold: true, size: 20, after: 120 }),
  new Paragraph({
    spacing: { after: 100 },
    children: [new TextRun({ text: "달러화 스테이블코인과 비달러화 스테이블코인 간", size: 40, bold: true, color: INK, font: FONT })],
  }),
  new Paragraph({
    spacing: { after: 260 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: ACCENT, space: 10 } },
    children: [new TextRun({ text: "아비트라지 기회 분석", size: 40, bold: true, color: ACCENT, font: FONT })],
  }),
  P("EURC ↔ USD 스테이블코인 베이시스의 수준 · 구조 · 지속성 · 실행 가능성", { size: 22, color: INK2, after: 700 }),
  P([{ t: "분석 기간   ", b: true }, { t: `${W.start} ~ ${W.end} (${W.calendar_days}일)` }], { after: 100, size: 20 }),
  P([{ t: "관측 표본   ", b: true }, { t: `일별 ${W.obs_with_eurc}건 수집 · 품질 검증 후 ${W.clean_obs}건 분석` }], { after: 100, size: 20 }),
  P([{ t: "대상 자산   ", b: true }, { t: "EURC(비달러 레그) vs USDT · USDC · DAI · USDP · USDD · GUSD · TUSD(달러 레그)" }], { after: 100, size: 20 }),
  P([{ t: "작성일       ", b: true }, { t: "2026년 8월 21일" }], { after: 900, size: 20 }),
  CALLOUT("한 줄 요약", [
    "품질 검증을 거친 데이터에서 EURC와 USD 스테이블코인 사이의 평균 베이시스는 +4.8bp, 절대값 중앙값은 10.6bp로 현실적인 왕복 거래비용(추정 20~45bp)을 밑돈다. 괴리의 96%는 유로화 레그에서 발생하며, 평균회귀 반감기는 0.65일로 일간 데이터로는 포착이 불가능하다. 즉 이 시장의 아비트라지는 존재하되 인트라데이 인프라와 기관 상환 계정을 갖춘 참가자에게만 유효하다.",
  ]),
  new Paragraph({ children: [new PageBreak()] }),
);

/* ---------------------------------------------------------------- 목차 */
add(
  H1("목차"),
  new TableOfContents("목차", { hyperlink: true, headingStyleRange: "1-3" }),
  new Paragraph({ children: [new PageBreak()] }),
);

/* ------------------------------------------------------------- 1. 요약 */
add(
  H1("1. 요약"),
  P("본 리포트는 달러에 연동된 스테이블코인과 달러 이외 통화에 연동된 스테이블코인 사이에 실제로 아비트라지 기회가 존재하는지를, 2025년 5월 30일부터 2026년 8월 21일까지 449일간의 일별 시세 데이터로 검증한 결과다. 분석의 축은 하나의 질문이다. 온체인에서 형성되는 유로/달러 내재환율이 법정 외환시장의 EUR/USD와 얼마나 벌어지며, 그 괴리가 거래비용을 넘어설 만큼 크고 오래 지속되는가."),

  H2("1.1 핵심 발견"),
  BUL([{ t: "괴리는 작다. ", b: true }, { t: `품질 검증 후 베이시스는 평균 ${sg(B.mean)}bp, 표준편차 ${f(B.sd)}bp, 절대값 중앙값 10.6bp였다. 관측일의 ${f(TH["15"].pct, 0)}%만이 15bp를 넘었고, 30bp를 넘은 날은 ${f(TH["30"].pct, 0)}%에 불과했다.` }]),
  BUL([{ t: "괴리는 거의 전적으로 비달러 레그에서 나온다. ", b: true }, { t: `베이시스 분산의 ${f(R.decomposition.share_eurc_leg_pct, 0)}%가 EURC 레그(표준편차 ${f(EL.sd)}bp)에서 발생했고, USD 레그는 표준편차 ${f(UL.sd)}bp로 훨씬 정밀했다. 두 레그의 상관은 ${sg(R.decomposition.corr, 2)}로 사실상 무관하다.` }]),
  BUL([{ t: "페어 선택이 신호만큼 중요하다. ", b: true }, { t: `같은 날짜에도 어떤 USD 스테이블코인을 자금 조달 레그로 쓰느냐에 따라 베이시스가 중앙값 ${f(R.pair_spread_bp.median, 0)}bp 달라졌다. EURC/TUSD의 평균 베이시스는 ${sg(pairs.TUSD.mean)}bp, EURC/USDC는 ${sg(pairs.USDC.mean)}bp로 25bp 이상 차이가 난다.` }]),
  BUL([{ t: "괴리는 오래 살아남지 않는다. ", b: true }, { t: `AR(1) 계수 ${f(R.persistence.ar1, 2)}, 평균회귀 반감기 ${f(R.persistence.half_life_days, 2)}일이다. 하루가 채 지나기 전에 절반이 사라지므로, 일 1회 스냅샷을 보고 진입하는 전략으로는 구조적으로 포착할 수 없다.` }]),
  BUL([{ t: "원시 데이터를 그대로 쓰면 정반대 결론이 나온다. ", b: true }, { t: `정제 전 베이시스는 평균 ${sg(BR.mean)}bp, 표준편차 ${f(BR.sd)}bp로, 상시적인 대형 아비트라지가 존재하는 것처럼 보인다. 수집한 ${W.obs_with_eurc}일 중 ${W.flagged_any}일(${f(W.flagged_any / W.obs_with_eurc * 100, 0)}%)이 시세 피드 결함이었다(3.3절).` }]),
  BUL([{ t: "시장 규모가 실질적 상한이다. ", b: true }, { t: "비달러 스테이블코인 전체 유통량은 약 20억 달러로 스테이블코인 시장(약 3,210억 달러)의 0.4~0.6%에 그친다. 베이시스가 벌어져도 담을 수 있는 자본이 제한적이다." }]),

  H2("1.2 판정"),
  CALLOUT("실행 가능성 판정", [
    "① 일간 빈도 · 소매 실행: 불가. 평균 괴리(13.5bp)가 왕복 비용 추정치(20~45bp)를 밑돌고, 신호의 반감기가 1일 미만이다.",
    "② 인트라데이 · 기관 실행(Circle Mint 상환 계정 + 자동화된 DEX 라우팅): 조건부 가능. 30bp 초과 사건이 관측일의 8.0%(발생률 환산 연 29일 수준)에서 나타나며, 이 구간에 한해 비용 차감 후 잔여 마진이 남는다. 다만 회당 집행 가능 규모가 작아 절대 수익의 상한이 낮다.",
    "③ 실질적으로 더 큰 기회는 아비트라지 자체가 아니라 페어 선택과 자금 조달 레그 최적화에 있다. USD 스테이블코인 간 상시 가격차(중앙값 22bp)가 유로 레그 괴리보다 크고 안정적이다.",
  ]),
  new Paragraph({ children: [new PageBreak()] }),
);

/* --------------------------------------------------- 2. 분석 대상과 범위 */
add(
  H1("2. 분석 대상과 범위"),
  H2("2.1 시장 구조: 달러가 사실상 전부인 시장"),
  P("스테이블코인 시장은 2026년 4월 말 시가총액 약 3,210억 달러로 사상 최고치를 기록했고 연환산 결제액은 33조 달러 수준에 이르렀다. 그러나 이 시장은 통화 구성에서 극단적으로 편중되어 있다. 달러 연동 자산이 전체의 99.4~99.6%를 차지하며, 달러 이외 통화에 연동된 스테이블코인은 모두 합쳐야 약 20억 달러로 사상 최고치를 갱신한 수준이다."),
  P("이 비대칭이 본 분석의 출발점이자 제약이다. 아비트라지가 성립하려면 양쪽 다리 모두에 유동성이 있어야 하는데, 비달러 쪽은 달러 쪽보다 두 자릿수 이상 얕다. 아래 표는 주요 비달러 스테이블코인의 규모다."),
  CAP("표 1. 주요 비달러 스테이블코인 현황 (2026년)"),
  TBL(
    ["자산", "연동 통화", "규모", "특징"],
    [
      ["EURC (Circle)", "EUR", "약 4.02억 유로", "비달러 부문 최대. 2026년 8월 €400M 돌파, 1년간 5배 성장"],
      ["EURCV (SG Forge)", "EUR", "약 0.94~1.38억 달러", "소시에테제네랄 발행, MiCA 준수"],
      ["BRZ (Transfero)", "BRL", "약 4.45억 달러", "월 이체액 약 4억 달러, 전년 대비 8배"],
      ["EURI", "EUR", "약 0.51억 달러", "2026년 MiCA 준수 신규 진입"],
      ["JPYC", "JPY", "약 0.42억 달러", "회전율이 유통량의 100%를 상회 — 보유가 아닌 결제 용도"],
      ["EURe (Monerium)", "EUR", "약 0.30억 달러", "전자화폐기관 발행"],
      ["XSGD (StraitsX)", "SGD", "약 0.12억 달러", "누적 온체인 결제 100억 달러 이상"],
      ["비달러 합계", "—", "약 20억 달러", "스테이블코인 시장의 0.4~0.6%"],
    ],
    [1.5, 0.85, 1.35, 2.6], { leftAll: true, boldRows: [7] },
  ),
  SRC("출처: CoinGecko, Forbes, Arkham, Dune Analytics, CoinDesk, Circle 공시 (2026년 3~8월 보도 기준). 규모는 보도 시점이 서로 달라 동일 시점 비교가 아니다."),

  H2("2.2 EURC를 분석 대상으로 삼은 이유"),
  P("본 분석은 비달러 레그로 EURC 한 종목을 사용한다. 세 가지 이유가 있다."),
  BUL("규모. EURC는 비달러 스테이블코인 중 단일 최대 자산이며, 유로화 스테이블코인 부문(약 7.8~9.1억 달러)의 절반 이상을 차지한다. 비달러 아비트라지를 논할 때 실제로 자본을 담을 수 있는 거의 유일한 자산이다."),
  BUL("상환 경로의 명확성. Circle Mint 계정을 통해 EURC를 1:1로 유로 법정통화와 교환할 수 있고 발행·상환 자체에는 스프레드나 건당 수수료가 붙지 않는다. 아비트라지의 청산 다리가 이론이 아니라 실제로 존재한다."),
  BUL("데이터 가용성. 본 분석에 사용한 일별 시세 데이터셋이 커버하는 비달러 스테이블코인은 EURC가 유일하다(6.2절 참조)."),

  H2("2.3 다루지 못한 범위"),
  P("아래 항목은 이번 분석에 포함되지 않았다. 결론을 읽을 때 반드시 함께 고려해야 한다."),
  BUL([{ t: "EURC 이외의 비달러 스테이블코인. ", b: true }, { t: "EURS · EURe · EURCV · EURI · XSGD · BRZ · JPYC 등은 접근 가능한 데이터 소스에 일별 시계열이 존재하지 않아 정량 분석에서 제외했다. 이들은 EURC보다 유동성이 얕으므로 베이시스가 더 크고 더 오래 지속될 개연성이 높다 — 즉 본 리포트의 수치는 비달러 스테이블코인 아비트라지 기회의 하한선으로 읽는 것이 타당하다." }]),
  BUL([{ t: "호가 스프레드와 시장 깊이. ", b: true }, { t: "사용한 데이터는 일 1회 집계 중간가로, 매수·매도 호가와 주문장 깊이 정보가 없다. 따라서 실제 체결 가능 규모와 가격 충격을 직접 추정할 수 없다." }]),
  BUL([{ t: "인트라데이 변동. ", b: true }, { t: "일별 스냅샷이므로 하루 안에서 벌어졌다 닫히는 괴리는 관측되지 않는다. 4.4절의 반감기 추정치를 감안하면 실제 기회의 상당 부분이 이 사각지대에 있다." }]),
  BUL([{ t: "체인별 · 거래소별 가격차. ", b: true }, { t: "EURC는 다수 체인에 발행되며 체인 간 가격차 자체가 별도의 아비트라지 축이지만, 집계 시세만으로는 분리할 수 없다." }]),
  new Paragraph({ children: [new PageBreak()] }),
);

/* ------------------------------------------------ 3. 데이터와 방법론 */
add(
  H1("3. 데이터와 방법론"),
  H2("3.1 데이터 수집"),
  P(`시세 데이터는 공개 환율 데이터셋(@fawazahmed0/currency-api)의 일별 스냅샷을 사용했다. 이 데이터셋은 200종 이상의 법정통화와 주요 암호자산 시세를 매일 하나의 배포 버전으로 고정 공개하므로, 과거 시점의 값이 사후에 수정되지 않는다는 장점이 있다. ${R.source.full_start}부터 ${R.source.full_end}까지 ${R.source.full_days}개 일별 버전을 모두 내려받아 USD 기준 환율 파일을 추출했다.`),
  P(`EURC 시세가 데이터셋에 처음 등장한 날은 ${R.source.eurc_first_obs}이지만 2024년 하반기부터 2025년 4월까지는 관측이 단속적이다. 연속적인 시계열이 확보되는 ${W.start}을 분석 시작일로 삼았고, 이 구간에서 EURC 관측 커버리지는 ${f(W.coverage_pct, 1)}%다.`),

  H2("3.2 베이시스의 정의"),
  P("데이터는 USD를 기준통화로 하는 환율 형태(1 USD당 x 단위)로 주어지므로, 자산 x 1단위의 달러 가격은 그 역수다. 여기서 세 가지 지표를 정의한다."),
  CALLOUT("지표 정의", [
    "EURC 레그(bp) = ( EURC의 달러가격 ÷ 법정 EUR/USD − 1 ) × 10,000  →  비달러 스테이블코인이 자기 기초통화에서 얼마나 벗어났는가",
    "USD 레그(bp) = ( USD 스테이블코인의 달러가격 ÷ 1 − 1 ) × 10,000  →  달러 스테이블코인이 1달러에서 얼마나 벗어났는가",
    "베이시스(bp) = ( EURC 내재 EUR/USD ÷ 법정 EUR/USD − 1 ) × 10,000  ≈  EURC 레그 − USD 레그",
  ]),
  P("베이시스가 음수라는 것은 온체인에서 유로를 사는 값이 외환시장보다 싸다는 뜻이다. 이때의 차익거래는 USD 스테이블코인으로 EURC를 매수하고, Circle에서 EURC를 유로로 1:1 상환한 뒤, 유로를 외환시장에서 달러로 매도하는 경로다. 양수면 방향이 반대가 된다."),
  P(`USD 레그는 특정 코인 하나에 의존하지 않도록 정상 USD 스테이블코인 7종(USDT · USDC · DAI · USDP · USDD · GUSD · TUSD) 달러가격의 중앙값을 사용했다. 단일 시리즈 오류가 결과 전체를 오염시키는 것을 막기 위한 조치이며, 실제로 이 선택이 결정적이었다(3.3절).`),

  H2("3.3 데이터 품질 검증 — 이 리포트에서 가장 중요한 절"),
  P("시세 API를 그대로 신뢰하면 존재하지 않는 아비트라지가 만들어진다. 수집 데이터를 교차 검증한 결과 세 종류의 결함을 확인했다."),
  CAP("표 2. 확인된 데이터 결함과 대응"),
  TBL(
    ["결함", "증상", "판정 근거", "대응"],
    [
      ["FRAX 티커 불연속", "2025년 2~3분기 $1 대비 +100~+277% 이탈, 최대 +27,705bp", "같은 기간 다른 USD 스테이블코인은 모두 $1 근처. 토큰 재구성(frxUSD 전환)으로 동일 티커가 다른 자산을 지시한 것으로 판단", "분석에서 전면 제외"],
      ["USDC 시리즈 오염", "2025년 6~10월 USDC가 $1.009~$1.014로 표시(+90~136bp)", "동일 일자 USDT · DAI는 $1.000 근처. USDC가 5개월간 1% 넘게 프리미엄에 거래된 사실은 없음", "USD 레그를 7종 중앙값으로 대체 + 해당 95일 플래그"],
      ["EURC 소스 전환 아티팩트", "2026-07-31~08-10 EURC 가격이 1.1219와 1.1492 두 레벨을 격일로 왕복(약 2.4% 오프셋)", "동일 기간 Circle은 EURC 유통량 사상 최고치(€402M, 8월 13일 기준)를 공시했고 디페그 보도가 없음. 2025-07-04/05, 2026-06-19/24/25도 같은 유형", "MAD 기반 로버스트 필터로 17일 플래그"],
      ["BUSD · FEI", "발행 중단 · 프로토콜 청산 자산", "잔존 유동성 희박, +815bp 단일 이상치 관측", "분석에서 제외"],
    ],
    [1.3, 1.75, 1.85, 1.4], { leftAll: true },
  ),
  SRC("이상치 판정: 중앙값절대편차(MAD) 기준 로버스트 z-score 6 초과 또는 절대값 100bp 초과."),
  P(`정제의 효과는 결론을 바꾸는 수준이다. 원시 데이터에서 베이시스는 평균 ${sg(BR.mean)}bp · 표준편차 ${f(BR.sd)}bp로, 상시적으로 수십 bp의 차익이 방치되고 있는 시장처럼 보인다. 결함 일자 ${W.flagged_any}건을 제거하면 평균 ${sg(B.mean)}bp · 표준편차 ${f(B.sd)}bp로 바뀐다. 표준편차가 3분의 1 이하로 줄어든다.`),
  CAP("표 3. 정제 전후 베이시스 비교 (bp)"),
  TBL(
    ["구분", "관측일", "평균", "중앙값", "표준편차", "5분위", "95분위", "절대값 평균"],
    [
      ["정제 전 (원시 피드)", String(BR.n), sg(BR.mean), sg(BR.median), f(BR.sd), sg(BR.p05), sg(BR.p95), f(BR.mean_abs)],
      ["정제 후 (분석 대상)", String(B.n), sg(B.mean), sg(B.median), f(B.sd), sg(B.p05), sg(B.p95), f(B.mean_abs)],
    ],
    [1.5, 0.6, 0.6, 0.66, 0.72, 0.6, 0.64, 0.78], { boldRows: [1] },
  ),
  P([{ t: "실무적 함의. ", b: true }, { t: "스테이블코인 아비트라지를 자동화하려는 시스템은 단일 가격 소스를 신뢰해서는 안 된다. 최소한 복수 소스의 교차 검증과 페어 간 정합성 검사(같은 날 USD 스테이블코인들이 서로 얼마나 벌어져 있는가)를 진입 조건에 포함해야 한다. 본 데이터에서 이 검사만으로 전체 관측의 26.6%를 걸러낼 수 있었다." }]),
  new Paragraph({ children: [new PageBreak()] }),
);

/* --------------------------------------------------------- 4. 분석 결과 */
add(
  H1("4. 분석 결과"),
  H2("4.1 베이시스의 수준과 분포"),
  P(`정제 후 ${B.n}일 관측에서 베이시스는 평균 ${sg(B.mean)}bp, 중앙값 ${sg(B.median)}bp였다. 부호는 EURC가 소폭 고평가된 쪽으로 치우쳤으나(음수 비중 ${f(B.pct_neg, 0)}%), 평균의 절대 크기 자체가 5bp 미만이라 방향성 있는 구조적 편의로 보기는 어렵다. 의미 있는 것은 산포다. 표준편차 ${f(B.sd)}bp, 5~95분위 구간은 ${sg(B.p05)}bp에서 ${sg(B.p95)}bp까지다.`),
  ...FIG("fig1_basis_timeseries.png", "그림 1. 아비트라지 베이시스 시계열. 회색 밴드는 ±15bp. 하단 붉은 눈금은 피드 이상치로 제외한 일자."),
  P("그림 1에서 두 가지가 드러난다. 첫째, 시계열의 대부분이 ±15bp 밴드 안팎에 머문다. 둘째, 이탈은 산발적 스파이크 형태이지 지속되는 레짐이 아니다. 2026년 8월 말 구간에서 −30~−66bp의 음의 이탈이 관측되는데, 이는 이상치 필터를 통과한 값들로 실제 EURC 할인일 가능성이 있어 6.3절에서 별도로 다룬다."),
  ...FIG("fig2_distribution.png", "그림 2. 베이시스 분포. 0 부근에 집중되고 양측 꼬리가 얇다.", 5.6),
  P(`절대값 기준으로 보면 중앙값 10.6bp, 75분위 19.1bp, 90분위 27.1bp, 99분위 55.7bp다. 다시 말해 열흘 중 아흐레는 괴리가 30bp 미만이다.`),

  H2("4.2 괴리는 어디에서 오는가 — 레그별 분해"),
  P("베이시스는 두 개의 독립적인 페그 이탈이 합쳐진 값이다. 유로 쪽이 흔들려서 생기는가, 달러 쪽이 흔들려서 생기는가는 리스크 관리상 전혀 다른 문제다."),
  ...FIG("fig3_decomposition.png", "그림 3. EURC 레그와 USD 레그의 시계열 비교."),
  CAP("표 4. 레그별 기여도 분해"),
  TBL(
    ["구성 요소", "표준편차 (bp)", "분산", "베이시스 분산 대비 비중"],
    [
      ["EURC 레그 (비달러 측)", f(EL.sd), f(R.decomposition.var_eurc_leg, 0), f(R.decomposition.share_eurc_leg_pct, 1) + "%"],
      ["USD 레그 (달러 측)", f(UL.sd), f(R.decomposition.var_usd_leg, 0), f(R.decomposition.share_usd_leg_pct, 1) + "%"],
      ["두 레그 간 공분산", "—", f(R.decomposition.cov, 1), "상관 " + sg(R.decomposition.corr, 2)],
    ],
    [2.3, 1.3, 1.1, 1.6],
  ),
  P(`결과는 명확하다. 베이시스 분산의 ${f(R.decomposition.share_eurc_leg_pct, 0)}%가 EURC 레그에서 나온다. USD 레그의 표준편차는 ${f(UL.sd)}bp로 유로 레그(${f(EL.sd)}bp)의 3분의 1에 불과하다. 두 레그의 상관은 ${sg(R.decomposition.corr, 2)}로 사실상 독립이므로, 둘이 서로 상쇄해 주기를 기대할 수 없다.`),
  P("이는 비달러 스테이블코인 아비트라지의 본질을 요약한다. 이 거래의 리스크와 수익은 달러 쪽이 아니라 비달러 쪽 유동성에서 발생한다. 달러 스테이블코인 시장은 이미 충분히 효율적이며, 비효율은 얕은 쪽에 남아 있다."),
  ...FIG("fig4_usd_legs.png", "그림 4. USD 스테이블코인별 $1 대비 페그 이탈. 점은 평균, 막대는 5~95분위.", 5.5),
  P(`다만 USD 레그가 "정밀하다"는 것이 "동일하다"는 뜻은 아니다. 표 5에서 보듯 코인별 평균 이탈은 USDC ${sg(legs.USDC.mean)}bp에서 TUSD ${sg(legs.TUSD.mean)}bp까지 24bp 범위에 흩어져 있고, 이 편차는 시간에 따라 무작위로 변하는 것이 아니라 코인별로 고착되어 있다. TUSD와 GUSD는 관측 기간 내내 $1을 밑돌았다.`),
  CAP("표 5. USD 스테이블코인별 페그 이탈 (bp, 정제 후)"),
  TBL(
    ["자산", "관측일", "평균", "중앙값", "표준편차", "최소", "최대", "절대값 평균"],
    Object.keys(legs).sort((a, b) => legs[a].mean - legs[b].mean).map((k) => [
      k, String(legs[k].n), sg(legs[k].mean), sg(legs[k].median), f(legs[k].sd),
      sg(legs[k].min), sg(legs[k].max), f(legs[k].mean_abs),
    ]),
    [0.85, 0.68, 0.68, 0.75, 0.85, 0.68, 0.68, 0.88],
  ),

  H2("4.3 페어 선택 효과"),
  P(`아비트라지 신호를 계산할 때 어떤 USD 스테이블코인을 상대 통화로 쓸지는 사소한 구현 선택처럼 보이지만, 실제로는 신호 자체와 비슷한 크기의 효과를 낸다. 같은 날짜에 7개 페어의 베이시스를 모두 계산했을 때 최댓값과 최솟값의 차이는 중앙값 ${f(R.pair_spread_bp.median, 0)}bp, 95분위 ${f(R.pair_spread_bp.p95, 0)}bp였다.`),
  ...FIG("fig8_pairs.png", "그림 5. 페어별 베이시스 분포. 자금 조달 레그 선택만으로 평균이 25bp 이상 이동한다.", 5.5),
  CAP("표 6. 페어별 베이시스 (bp, 정제 후)"),
  TBL(
    ["페어", "관측일", "평균", "중앙값", "표준편차", "5분위", "95분위", "음수 비중"],
    Object.keys(pairs).sort((a, b) => pairs[a].mean - pairs[b].mean).map((k) => [
      "EURC / " + k, String(pairs[k].n), sg(pairs[k].mean), sg(pairs[k].median),
      f(pairs[k].sd), sg(pairs[k].p05), sg(pairs[k].p95), f(pairs[k].pct_neg, 0) + "%",
    ]),
    [1.15, 0.62, 0.66, 0.72, 0.8, 0.66, 0.66, 0.78],
  ),
  P("해석에 주의가 필요하다. EURC/TUSD의 평균 베이시스가 +20.6bp로 가장 높은 것은 EURC가 비싸서가 아니라 TUSD가 상시 $1을 밑돌기 때문이다(표 5). 즉 이 수치는 유로-달러 괴리가 아니라 TUSD의 자체 할인을 반영한다. 반대로 말하면, TUSD를 싸게 조달할 수 있는 참가자는 동일한 유로 레그 거래에서 20bp가량 유리한 진입가를 얻는다. 실무에서는 이것이 유로 베이시스를 쫓는 것보다 안정적인 수익원이다."),
  P("페어 간 베이시스 상관은 USDC 기준으로 USDT 0.81, GUSD 0.83, DAI 0.76, TUSD 0.54 수준이다. 상관이 1보다 뚜렷이 낮다는 사실 자체가 USD 레그 선택이 독립적인 의사결정 변수임을 보여준다."),

  H2("4.4 지속성 — 기회는 얼마나 오래 살아있는가"),
  P("차익이 존재하는지보다 중요한 것은 그것을 잡을 시간이 있는지다."),
  ...FIG("fig6_autocorr.png", "그림 6. 베이시스 자기상관. 시차 2일 만에 0.14로 떨어진다.", 4.6),
  P(`1일 자기상관은 ${f(R.persistence.ar1, 2)}, 2일 ${f(R.autocorr.lag2, 2)}, 5일 ${f(R.autocorr.lag5, 2)}로 급격히 감쇠한다. AR(1) 모형으로 추정한 평균회귀 반감기는 ${f(R.persistence.half_life_days, 2)}일이다.`),
  CALLOUT("반감기 0.65일이 의미하는 것", [
    "관측 간격(1일)보다 짧은 반감기는, 일별 데이터로 관측한 괴리의 상당 부분이 다음 관측 시점에는 이미 사라져 있다는 뜻이다.",
    "일 1회 스냅샷을 보고 진입하는 전략은 구조적으로 늦는다. 이 시장에서 아비트라지를 실행하려면 최소한 시간 단위, 현실적으로는 분 단위 가격 감시와 자동 집행이 필요하다.",
    "동시에, 반감기가 짧다는 것은 진입에 성공했을 때 회수도 빠르다는 뜻이다. 자본 회전율은 높다.",
  ]),

  H2("4.5 기회의 빈도"),
  P("특정 임계치를 넘는 괴리가 얼마나 자주 나타나는지는 왕복 비용과 직접 비교할 수 있는 형태의 질문이다."),
  ...FIG("fig5_thresholds.png", "그림 7. 임계치별 기회 발생 빈도.", 5.5),
  CAP("표 7. 임계치별 기회 발생 빈도 (정제 후 301일 기준)"),
  TBL(
    ["임계치 (bp)", "초과 일수", "비중", "초과 시 평균 |베이시스|", "임계치 초과분"],
    Object.keys(TH).map((k) => [
      k, String(TH[k].days), f(TH[k].pct, 0) + "%", f(TH[k].mean_abs_when_hit), f(TH[k].mean_excess_over_t),
    ]),
    [1.15, 1.05, 0.9, 1.85, 1.35],
  ),
  P(`왕복 비용을 30bp로 가정하면 이를 넘는 날은 ${TH["30"].days}일, 관측일의 ${f(TH["30"].pct, 1)}%다. 관측 공백이 있으므로 일수가 아니라 발생률로 환산해야 하며, 이 비율이 유지된다면 연간 약 ${f(TH["30"].pct / 100 * 365, 0)}일에 해당한다. 이 날들의 평균 괴리는 ${f(TH["30"].mean_abs_when_hit)}bp이므로, 비용 차감 후 회당 약 ${f(TH["30"].mean_excess_over_t)}bp의 이론적 잔여 마진이 남는다.`),

  H2("4.6 시간에 따른 변화와 변동성 레짐"),
  ...FIG("fig7_monthly.png", "그림 8. 월별 평균 베이시스."),
  P("월별로 보면 2025년 하반기에는 EURC가 소폭 고평가(+8~+12bp)된 상태가 이어지다가 2025년 11월 이후 0 근처로 수렴했고, 2026년 5~6월에 다시 +12~+17bp로 벌어진 뒤 8월에는 −23bp로 반전했다. 방향이 수개월 단위로 뒤집히는 패턴은 구조적 편의보다는 유동성 공급의 부침에 가깝다."),
  CAP("표 8. 변동성 레짐별 베이시스"),
  TBL(
    ["EUR/USD 변동성 레짐", "관측일", "평균 변동성(연율)", "평균 베이시스", "평균 |베이시스|", "베이시스 표준편차"],
    ["저변동", "중변동", "고변동"].map((k) => [
      k, String(R.vol_regime[k].n), f(R.vol_regime[k].vol_mean, 2) + "%",
      sg(R.vol_regime[k].basis_mean), f(R.vol_regime[k].basis_mean_abs), f(R.vol_regime[k].basis_sd),
    ]),
    [1.5, 0.7, 1.15, 1.0, 1.05, 0.9],
  ),
  P(`관측 기간 EUR/USD의 연율 변동성은 5.22%로 역사적으로 낮은 수준이었다. 레짐별로 나누면 고변동 구간(평균 6.74%)의 평균 |베이시스|는 ${f(R.vol_regime["고변동"].basis_mean_abs)}bp로 저변동 구간(${f(R.vol_regime["저변동"].basis_mean_abs)}bp)보다 크다. 기초 통화쌍이 움직일수록 온체인 가격이 따라가지 못하면서 괴리가 벌어지는 관계가 존재하지만, 그 차이는 4bp 남짓으로 크지 않다.`),
  P(`다만 이 관계의 일부는 실제 시장 현상이 아니라 측정 방식에서 온다. 베이시스 일간 변화와 EUR/USD 일간 수익률의 상관은 ${f(R.timing_diagnostic.corr_dbasis_vs_eurusd_ret, 2)}이며, 회귀계수는 EUR/USD가 1% 움직일 때 측정 베이시스가 ${f(R.timing_diagnostic.beta_bp_per_1pct_move)}bp 이동하는 것으로 나온다. EURC 시세와 법정환율 스냅샷의 채집 시각이 완전히 일치하지 않아 생기는 잔여 편의로, 변동성이 큰 날일수록 겉보기 아비트라지를 부풀린다. 실행 판단 시에는 이 부분을 차감해야 한다.`),
  new Paragraph({ children: [new PageBreak()] }),
);

/* --------------------------------------------------- 5. 실행 가능성 평가 */
add(
  H1("5. 실행 가능성 평가"),
  H2("5.1 왕복 비용 구조"),
  P("베이시스가 비용을 넘는지 판단하려면 왕복 거래비용을 명시해야 한다. 아래는 EURC ↔ USD 스테이블코인 왕복(온체인 스왑 → Circle 상환 → 외환 매도 → 재조달)의 비용 추정이다."),
  CAP("표 9. 왕복 비용 추정 — 가정"),
  TBL(
    ["비용 항목", "추정 (bp)", "근거 및 가정"],
    [
      ["DEX 스왑 수수료", "5 ~ 10", "안정자산 페어 수수료 티어 0.01~0.05%, 왕복 2회 가정"],
      ["슬리피지 · 가격 충격", "5 ~ 25", "집행 규모와 풀 깊이에 좌우. 명목 100만 달러 기준 추정 범위"],
      ["가스 (L2 기준)", "1 미만", "이더리움 메인넷 직접 실행 시에는 규모에 따라 크게 상승"],
      ["Circle Mint 발행 · 상환", "0", "1:1 교환, 스프레드 및 건당 발행 수수료 없음. 단 2026년 3월 15일부터 순상환 활동이 임계를 넘으면 추가 수수료 부과 가능"],
      ["SEPA · 은행 이체", "1 ~ 3", "건당 정액 수수료를 명목 대비 환산. 소액일수록 불리"],
      ["EUR/USD 외환 스팟", "1 ~ 2", "기관 스프레드 기준"],
      ["자본 조달 · 결제 지연", "2 ~ 5", "상환 및 은행 결제에 소요되는 T+0~T+2 구간의 자본 비용"],
      ["합계 (현실적 범위)", "20 ~ 45", "소매 · 온체인 전용 경로는 상단, 기관 · L2 · 대량 집행은 하단"],
    ],
    [1.55, 0.95, 3.8], { leftAll: true, boldRows: [7] },
  ),
  SRC("주: 본 표는 공개된 수수료 구조와 통상적 시장 관행에 기반한 저자 추정이며, 수집 데이터에서 산출된 값이 아니다. 실제 비용은 참가자 지위·규모·경로에 따라 크게 달라진다."),
  P(`이 비용 구조를 4.1절의 분포와 겹쳐 보면 판정이 나온다. 베이시스 절대값의 중앙값은 10.6bp로 비용 하한(20bp)에도 못 미친다. 비용 하한을 넘는 날은 관측일의 ${f(TH["20"].pct, 0)}%, 비용 상한(45bp)을 넘는 날은 약 3%다.`),

  H2("5.2 백테스트"),
  P("임계치 초과 시 진입해 베이시스가 축소되거나 부호가 뒤집힐 때 청산하는(최대 보유 10일) 단순 평균회귀 전략을 정제 데이터에 적용했다."),
  CAP("표 10. 백테스트 결과 (진입 임계치 / 왕복 비용 조합별)"),
  TBL(
    ["진입 임계치 (bp)", "가정 비용 (bp)", "거래 수", "평균 총이익 (bp)", "평균 순이익 (bp)", "승률", "평균 보유일"],
    Object.keys(BT).map((k) => {
      const m = k.match(/entry(\d+)_cost(\d+)/); const v = BT[k];
      return [m[1], m[2], String(v.n_trades), f(v.gross_mean_bp), f(v.net_mean_bp), f(v.hit_rate_pct, 0) + "%", f(v.avg_hold_days, 1)];
    }),
    [1.1, 1.0, 0.7, 1.05, 1.05, 0.6, 0.8],
  ),
  P("표면적으로는 모든 조합에서 평균 순이익이 양(+)이고 승률이 96~100%로 나온다. 그러나 이 숫자를 그대로 믿어서는 안 된다."),
  BUL([{ t: "표본 내 결과다. ", b: true }, { t: "진입 임계치를 사후적으로 선택했고, 표본 밖 검증을 하지 않았다." }]),
  BUL([{ t: "체결을 가정했다. ", b: true }, { t: "슬리피지와 시장 깊이를 반영하지 않아, 관측된 중간가에 원하는 규모를 체결할 수 있다고 전제한다. 표 9의 슬리피지 항목(5~25bp)이 가장 불확실한 부분이며, 임계치 30bp 조합의 평균 순이익(약 23~33bp)은 이 항목의 상단만으로도 대부분 상쇄된다." }]),
  BUL([{ t: "거래 수가 적다. ", b: true }, { t: "임계치 30bp 이상 조합에서 관측 301일 동안 6~18회에 불과해, 통계적 유의성을 논하기 어렵다." }]),
  BUL([{ t: "관측 빈도가 실행 빈도와 다르다. ", b: true }, { t: "반감기 0.65일인 신호를 일 1회 관측으로 잡는다는 설정 자체가 비현실적이다. 실제 인트라데이 실행은 더 많은 기회와 더 나쁜 체결가를 동시에 마주한다." }]),

  H2("5.3 종합 판정"),
  CAP("표 11. 참가자 유형별 실행 가능성"),
  TBL(
    ["참가자 유형", "판정", "근거"],
    [
      ["소매 · 단일 거래소 이용자", "불가", "Circle Mint 상환 경로 접근 불가. 거래소 스프레드와 출금 수수료만으로 평균 괴리(13.5bp)를 초과"],
      ["온체인 전용 트레이더 (상환 계정 없음)", "제한적", "EURC↔USDC 스왑 왕복만 가능하므로 법정 유로 앵커에 접근할 수 없다. 순수 가격 평균회귀 베팅이 되며 아비트라지가 아니다"],
      ["기관 (Circle Mint + 자동화 집행)", "조건부 가능", "30bp 초과 사건(관측일의 8.0%, 발생률 환산 연 29일)에서 비용 차감 후 잔여 마진 존재. 다만 회당 집행 규모 제약으로 절대 수익 상한이 낮다"],
      ["마켓메이커 · 유동성 공급자", "가장 유리", "베이시스를 쫓는 대신 스프레드를 제공하는 쪽. 반감기 0.65일의 빠른 회전은 재고 리스크를 낮춘다"],
    ],
    [1.95, 0.95, 3.4], { leftAll: true },
  ),
  P("종합하면, 달러화와 비달러화 스테이블코인 사이의 아비트라지는 존재하지만 그 크기가 이미 거래비용 수준까지 압축되어 있다. 이는 EURC 시장이 성숙했다는 신호로 읽는 것이 타당하다. 실제 수익 기회는 유로 레그의 괴리를 쫓는 데 있다기보다, ① 달러 레그 조달 최적화(4.3절)와 ② 괴리가 벌어지는 소수의 날에 대비한 상시 인프라 유지에 있다."),
  new Paragraph({ children: [new PageBreak()] }),
);

/* ------------------------------------------------------- 6. 리스크와 한계 */
add(
  H1("6. 리스크와 한계"),
  H2("6.1 전략 리스크"),
  BUL([{ t: "규모 제약. ", b: true }, { t: "비달러 스테이블코인 전체 유통량이 약 20억 달러다. 베이시스가 벌어져도 운용 가능한 자본이 제한되며, 대형 자본이 진입하는 순간 자기 가격 충격으로 기회가 소멸한다." }]),
  BUL([{ t: "상환 접근성. ", b: true }, { t: "1:1 상환은 Circle Mint 기관 계정 보유자에게만 열려 있다. 이 경로 없이는 아비트라지의 청산 다리가 성립하지 않는다. 2026년 3월 15일 시행된 상환 수수료 구조 변경으로 순상환이 지속되는 참가자에게는 추가 비용이 발생할 수 있다." }]),
  BUL([{ t: "재페그 실패 꼬리 리스크. ", b: true }, { t: "평균회귀를 전제한 포지션은 페그가 실제로 깨질 때 손실이 무한정 확대된다. 2023년 3월 USDC가 실리콘밸리은행 사태로 $0.87까지 하락한 사례가 있다. 반감기 0.65일이라는 통계는 평시의 성질이며 위기 시에는 성립하지 않는다." }]),
  BUL([{ t: "규제 리스크. ", b: true }, { t: "MiCA 전환 기간 종료 이후 유로 스테이블코인 지형이 재편되었다. 2026년 6월 기준 준수 자산은 8종이며 EURT · EURS · EURA는 준수 목록에서 이탈했고 EUROP · EURQ · EURI · EURAU가 신규 진입했다. 특정 자산에 인프라를 고정하는 것 자체가 리스크다." }]),
  BUL([{ t: "실행 리스크. ", b: true }, { t: "온체인 스왑, 상환, 은행 결제, 외환 매도가 순차적으로 이뤄지는 동안 가격이 움직인다. 반감기가 짧다는 것은 실행 지연이 곧 수익 소멸이라는 뜻이기도 하다." }]),

  H2("6.2 데이터 한계"),
  BUL([{ t: "단일 소스. ", b: true }, { t: "하나의 공개 데이터셋에 의존했다. 3.3절의 검증은 데이터셋 내부의 교차 검증(페어 간 정합성)이며, 독립적인 외부 소스와의 대조는 수행하지 못했다. 이 세션에서 CoinGecko · DefiLlama · 거래소 API · 중앙은행 환율 등 외부 시세 소스는 네트워크 정책상 접근이 차단되어 있었다." }]),
  BUL([{ t: "일 1회 스냅샷. ", b: true }, { t: "호가 스프레드, 시장 깊이, 인트라데이 변동이 관측되지 않는다. 실제 체결 가능성을 검증할 수 없다." }]),
  BUL([{ t: "스냅샷 시각 불일치. ", b: true }, { t: "EURC 시세와 법정 EUR/USD의 채집 시각 차이로 인한 잔여 편의가 확인된다(4.6절). EUR/USD 1% 변동당 약 16bp 규모다." }]),
  BUL([{ t: "비달러 커버리지 부족. ", b: true }, { t: "EURC 외 비달러 스테이블코인의 시계열을 확보하지 못했다. 더 얕은 자산일수록 베이시스가 클 것이므로, 본 리포트의 수치는 비달러 아비트라지 기회의 보수적 하한이다." }]),
  BUL([{ t: "관측 커버리지. ", b: true }, { t: `분석 창 449일 중 EURC 관측이 있는 날은 ${W.obs_with_eurc}일(${f(W.coverage_pct, 1)}%)이며, 품질 필터 통과 후 ${W.clean_obs}일이 남았다. 2026년 4~5월에 관측 공백이 집중되어 있다.` }]),

  H2("6.3 미해결 사항: 2026년 8월의 EURC 할인"),
  P("2026년 7월 31일부터 8월 10일 사이의 극단값은 피드 아티팩트로 판정해 제외했다(3.3절). 그러나 8월 11일 이후에도 −18~−70bp 수준의 음의 베이시스가 이어지며, 이 값들은 이상치 필터를 통과했다. 8월 평균은 −23bp로 관측 기간 중 가장 낮은 월간 값이다."),
  P("이 구간이 실제 EURC 할인인지 잔존하는 피드 편의인지는 본 데이터만으로 판별할 수 없다. 같은 기간 Circle은 EURC 유통량이 €402M로 사상 최고치를 기록했다고 공시했고 시장 스트레스 보도는 확인되지 않는다. 판별하려면 독립적인 거래소 호가 데이터가 필요하며, 이는 현재 접근 범위 밖이다. 실행 판단에 이 구간을 사용하기 전 반드시 별도 검증을 권고한다."),
  new Paragraph({ children: [new PageBreak()] }),
);

/* ---------------------------------------------------------- 7. 결론 */
add(
  H1("7. 결론 및 제언"),
  P("달러화 스테이블코인과 비달러화 스테이블코인 사이의 아비트라지는 실재하지만, 2025~2026년 EURC 시장에서 그 크기는 이미 거래비용 수준까지 압축되어 있다. 449일 관측에서 베이시스 절대값의 중앙값은 10.6bp였고, 왕복 비용 하한 추정치인 20bp를 넘은 날은 23%였다. 신호의 반감기는 0.65일로 일간 실행 주기보다 짧다."),
  H2("7.1 결론"),
  BUL("가격 괴리 자체는 비효율의 증거가 아니라 거래비용의 반영이다. EURC 시장은 이미 상당히 효율적이다."),
  BUL("남아 있는 비효율은 비달러 레그에 집중되어 있다(분산의 96%). 달러 레그는 정밀하다."),
  BUL("실행 가능성을 가르는 것은 신호 탐지 능력이 아니라 ① 인트라데이 집행 인프라와 ② 1:1 상환 계정 보유 여부다."),
  BUL("가장 재현성 높은 수익원은 유로 베이시스가 아니라 USD 스테이블코인 간 상시 가격차(중앙값 22bp, 코인별로 고착)의 활용이다."),
  H2("7.2 제언"),
  BUL([{ t: "다중 소스 검증을 시스템 요건으로. ", b: true }, { t: "단일 시세 API 의존은 존재하지 않는 아비트라지를 만들어낸다. 본 데이터에서 26.6%가 결함이었다. 최소 2개 독립 소스와 페어 간 정합성 검사를 진입 조건에 포함할 것." }]),
  BUL([{ t: "관측 주기를 분 단위로. ", b: true }, { t: "반감기 0.65일은 일별 관측 체계가 구조적으로 부적합함을 뜻한다. 후속 분석은 거래소 호가·체결 데이터를 인트라데이로 수집해야 한다." }]),
  BUL([{ t: "커버리지를 넓힐 것. ", b: true }, { t: "EURS · EURe · EURCV · XSGD · BRZ · JPYC로 대상을 확장하면 더 얕은 시장에서 더 큰 베이시스가 관측될 개연성이 높다. 유동성 대비 베이시스의 관계를 추정하는 것이 다음 단계로 적절하다." }]),
  BUL([{ t: "비용 모델을 실측으로 대체할 것. ", b: true }, { t: "표 9는 추정이다. 실제 풀 깊이와 체결 데이터로 슬리피지 곡선을 실측하면 임계치 설정의 근거가 크게 개선된다." }]),
  BUL([{ t: "8월 구간을 별도 검증할 것. ", b: true }, { t: "2026년 8월의 음의 베이시스가 실제 현상이라면 관측 기간 중 가장 큰 기회였다. 독립 소스로 우선 확인할 것을 권고한다." }]),
  new Paragraph({ children: [new PageBreak()] }),
);

/* -------------------------------------------------------------- 부록 */
const mon = R.monthly;
add(
  H1("부록 A. 월별 상세"),
  CAP("표 A1. 월별 베이시스 요약 (bp, 정제 후)"),
  TBL(
    ["월", "관측일", "평균", "표준편차", "최소", "최대", "절대값 평균", "EURC 레그", "USD 레그"],
    Object.keys(mon).map((k) => [
      k, String(mon[k].n), sg(mon[k].basis_mean), f(mon[k].basis_sd), sg(mon[k].basis_min),
      sg(mon[k].basis_max), f(mon[k].abs_mean), sg(mon[k].eurc_leg), sg(mon[k].usd_leg),
    ]),
    [0.72, 0.6, 0.62, 0.72, 0.62, 0.62, 0.85, 0.75, 0.7],
  ),

  H1("부록 B. 재현 절차"),
  P("본 리포트의 모든 수치는 아래 스크립트로 재현된다. 리포지토리 경로는 analysis/ 이하다."),
  CAP("표 B1. 산출물"),
  TBL(
    ["파일", "역할"],
    [
      ["scripts/collect.py", `npm 레지스트리의 일별 배포 버전 ${R.source.full_days}건에서 USD 기준 환율을 추출해 data/raw/에 저장`],
      ["scripts/analyze.py", "베이시스 산출, 데이터 품질 필터, 통계·지속성·분해·백테스트 계산 → data/results.json"],
      ["scripts/charts.py", "리포트용 차트 8종 생성 → charts/"],
      ["scripts/report.js", "본 Word 문서 생성"],
      ["data/panel.csv", "일별 전체 패널(플래그 포함)"],
      ["data/panel_clean.csv", "품질 필터 통과 패널"],
      ["data/results.json", "리포트에 인용된 모든 통계값"],
    ],
    [1.75, 4.55], { leftAll: true },
  ),
  P("실행 순서: python3 scripts/collect.py → python3 scripts/analyze.py → python3 scripts/charts.py → node scripts/report.js"),

  H1("부록 C. 출처"),
  P("시세 데이터", { bold: true, after: 60 }),
  BUL("@fawazahmed0/currency-api — npm 레지스트리 일별 배포 스냅샷 (2024-03-02 ~ 2026-08-21, 902일)"),
  P("시장 현황 (웹 검색으로 수집한 2차 자료)", { bold: true, before: 120, after: 60 }),
  BUL("CoinGecko, “The Rise of Non-USD Stablecoins and the Future of On-Chain Finance”"),
  BUL("Forbes, “Non-Dollar Stablecoins Hit $1.2 Billion As Local Currencies Go On-Chain” (2026-03-30)"),
  BUL("Arkham Intelligence, “Non-USD Stablecoins Reach $2B Circulating Supply”"),
  BUL("CoinDesk, “Non-dollar stablecoins are struggling to crack 0.5% of market share” (2026-05-20)"),
  BUL("Decta, “Euro Stablecoin Trends Report 2026”"),
  BUL("Cryptonomist, “MiCA Euro Stablecoins Surge Post Transitional Period” (2026-07-06)"),
  BUL("Circle, EURC 제품 페이지 및 Circle Mint 상환 구조 안내 (help.circle.com)"),
  BUL("Cryptopolitan / crypto.news / Blockchain.News, EURC €400M 유통량 관련 보도 (2026-08)"),
  P("주: 2차 자료의 수치는 보도 시점이 서로 달라 동일 시점 비교가 아니며, 본 리포트의 정량 분석(3~5장)은 1차 시세 데이터에만 기반한다.", { size: 17, color: INK2, before: 120 }),
);

/* ------------------------------------------------------------- 문서 조립 */
const doc = new Document({
  creator: "Choy", title: "달러화·비달러화 스테이블코인 아비트라지 분석",
  description: "EURC ↔ USD 스테이블코인 베이시스 분석 리포트",
  styles: {
    default: { document: { run: { font: FONT, size: 20, color: INK } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: ACCENT } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 23, bold: true, color: INK } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 21, bold: true, color: INK2 } },
    ],
  },
  numbering: {
    config: [{
      reference: "bullets",
      levels: [
        { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 340, hanging: 200 } } } },
        { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 680, hanging: 200 } } } },
      ],
    }],
  },
  features: { updateFields: true },
  sections: [{
    properties: {
      page: {
        margin: { top: convertInchesToTwip(1), bottom: convertInchesToTwip(1),
                  left: convertInchesToTwip(1.1), right: convertInchesToTwip(1.1) },
      },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT, spacing: { after: 0 },
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: RULE, space: 4 } },
          children: [new TextRun({
            text: "달러화·비달러화 스테이블코인 아비트라지 분석 · 2026년 8월",
            size: 16, color: INK2, font: FONT })],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER, spacing: { before: 60 },
          children: [new TextRun({ children: [PageNumber.CURRENT], size: 16, color: INK2, font: FONT })],
        })],
      }),
    },
    children: body,
  }],
});

const OUT = path.join(BASE, "..", "reports", "스테이블코인-아비트라지-분석-2026-08.docx");
Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf);
  console.log("작성 완료:", OUT, (buf.length / 1024).toFixed(0) + "KB");
});
