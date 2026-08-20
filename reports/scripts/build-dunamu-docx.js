const fs = require('fs');
const d = require('docx');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  PageBreak, ImageRun, PageOrientation, LevelFormat, convertInchesToTwip,
  Header, Footer, PageNumber, VerticalAlign, PositionalTab
} = d;

const FONT = "맑은 고딕";
const W = 9638;                      // content width (A4, 2cm margins)
const NAVY = "0F2F52", DEEP = "0B1D3A", BLUE = "1D5A8A", SKY = "2B7CB8";
const RED = "B03A2E", GREEN = "1A7F5A", AMBER = "B7791F";
const GREY = "64748B", LINE = "DBE3EC", ZEBRA = "F6F9FC", HLROW = "E8F2FB";

/* ---------------- helpers ---------------- */
const run = (t, o = {}) => new TextRun({ text: String(t), font: FONT, size: o.size || 18,
  bold: !!o.bold, italics: !!o.italics, color: o.color || "1E293B" });

const P = (t, o = {}) => new Paragraph({
  alignment: o.align || AlignmentType.LEFT,
  spacing: { before: o.before ?? 0, after: o.after ?? 100, line: o.line || 264 },
  indent: o.indent,
  border: o.border,
  children: Array.isArray(t) ? t : [run(t, o)]
});

// rich text: array of [text, opts]
const RP = (parts, o = {}) => P(parts.map(p => run(p[0], p[1] || {})), o);

const H1 = (num, t) => new Paragraph({
  spacing: { before: 340, after: 160 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 14, color: NAVY, space: 4 } },
  children: [ run(num + "  ", { size: 26, bold: true, color: SKY }),
              run(t, { size: 26, bold: true, color: DEEP }) ]
});

const H2 = (t) => new Paragraph({
  spacing: { before: 240, after: 100 },
  children: [ run("▍", { size: 21, bold: true, color: "38BDF8" }),
              run(" " + t, { size: 21, bold: true, color: "143A63" }) ]
});

const bullets = (items) => items.map(it => new Paragraph({
  numbering: { reference: "bul", level: 0 },
  spacing: { after: 70, line: 260 },
  children: Array.isArray(it) ? it.map(p => run(p[0], p[1] || {})) : [run(it)]
}));

const cell = (text, o = {}) => {
  const kids = Array.isArray(text)
    ? [ new Paragraph({ alignment: o.align || AlignmentType.RIGHT,
        spacing: { before: 40, after: 40, line: 240 },
        children: text.map(p => run(p[0], Object.assign({ size: o.size || 17 }, p[1] || {}))) }) ]
    : [ new Paragraph({ alignment: o.align || AlignmentType.RIGHT,
        spacing: { before: 40, after: 40, line: 240 },
        children: [ run(text, { size: o.size || 17, bold: o.bold, color: o.color }) ] }) ];
  return new TableCell({
    width: { size: o.w, type: WidthType.DXA },
    columnSpan: o.span,
    verticalAlign: VerticalAlign.CENTER,
    margins: { top: 60, bottom: 60, left: 110, right: 110 },
    shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: "auto" } : undefined,
    children: kids
  });
};

// rows: array of {cells:[...], kind:'head'|'hl'|'tot'|undefined}
function tbl(widths, rows) {
  const trs = rows.map((r, ri) => {
    const head = r.kind === "head", hl = r.kind === "hl", tot = r.kind === "tot";
    const fill = head ? NAVY : tot ? NAVY : hl ? HLROW : (ri % 2 === 0 ? "FFFFFF" : ZEBRA);
    return new TableRow({
      tableHeader: head,
      children: r.cells.map((c, i) => {
        const o = Object.assign({}, c);
        o.w = widths[i];
        o.fill = o.fill || fill;
        if (head || tot) { o.bold = true; o.color = "FFFFFF"; }
        if (hl) { o.bold = o.bold !== false; o.color = o.color || DEEP; }
        if (head) o.align = o.align || AlignmentType.CENTER;
        return cell(o.t, o);
      })
    });
  });
  return new Table({
    columnWidths: widths,
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    borders: {
      top:{style:BorderStyle.SINGLE,size:4,color:LINE}, bottom:{style:BorderStyle.SINGLE,size:4,color:LINE},
      left:{style:BorderStyle.SINGLE,size:4,color:LINE}, right:{style:BorderStyle.SINGLE,size:4,color:LINE},
      insideHorizontal:{style:BorderStyle.SINGLE,size:4,color:LINE},
      insideVertical:{style:BorderStyle.SINGLE,size:4,color:LINE}
    },
    rows: trs
  });
}

const cap = (t) => P(t, { size: 15, color: GREY, after: 200, line: 230 });

const callout = (title, bodyParts, warn, note) => new Table({
  columnWidths: [W],
  width: { size: W, type: WidthType.DXA },
  borders: {
    top:{style:BorderStyle.NONE}, bottom:{style:BorderStyle.NONE},
    left:{style:BorderStyle.SINGLE,size:18,color: warn ? "D97706" : SKY},
    right:{style:BorderStyle.NONE},
    insideHorizontal:{style:BorderStyle.NONE}, insideVertical:{style:BorderStyle.NONE}
  },
  rows: [ new TableRow({ children: [ new TableCell({
    width: { size: W, type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: warn ? "FEF6F0" : "F1F7FD", color: "auto" },
    margins: { top: 130, bottom: 130, left: 200, right: 160 },
    children: [
      P(title, { bold: true, color: DEEP, size: 19, after: 70 }),
      RP(bodyParts, { size: 18, after: note ? 90 : 0 }),
      ...(note ? [ P(note, { size: 16, color: GREY, after: 0, line: 240 }) ] : [])
    ]
  })]})]
});

const spacer = (h) => new Paragraph({ spacing: { after: h || 120 }, children: [] });
const pbreak = () => new Paragraph({ children: [ new PageBreak() ] });

/* ---------------- cover ---------------- */
const coverKpi = tbl([2410,2410,2409,2409], [
  { cells: [
    { t: "적정 기업가치 (중심값)", align: AlignmentType.CENTER },
    { t: "적정 주당가치", align: AlignmentType.CENTER },
    { t: "주식교환 산정가액", align: AlignmentType.CENTER },
    { t: "밸류에이션 갭", align: AlignmentType.CENTER } ], kind: "head" },
  { cells: [
    { t: "10.9조원", align: AlignmentType.CENTER, size: 28, bold: true, color: DEEP },
    { t: "317,000원", align: AlignmentType.CENTER, size: 28, bold: true, color: DEEP },
    { t: "15.1조원", align: AlignmentType.CENTER, size: 28, bold: true, color: DEEP },
    { t: "−28%", align: AlignmentType.CENTER, size: 28, bold: true, color: RED } ] },
  { cells: [
    { t: "레인지 9.5조 ~ 12.5조", align: AlignmentType.CENTER, size: 15, color: GREY },
    { t: "발행주식 약 3,440만주", align: AlignmentType.CENTER, size: 15, color: GREY },
    { t: "주당 439,252원 (2025.11)", align: AlignmentType.CENTER, size: 15, color: GREY },
    { t: "산정가액 대비 중심값", align: AlignmentType.CENTER, size: 15, color: GREY } ] }
]);

const cover = [
  spacer(1400),
  P("EQUITY RESEARCH · PRE-IPO", { size: 18, bold: true, color: SKY, align: AlignmentType.CENTER, after: 300 }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [ run("두나무(Dunamu)", { size: 60, bold: true, color: DEEP }) ] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 300 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 18, color: SKY, space: 14 } },
    children: [ run("기업가치 평가 리포트", { size: 60, bold: true, color: DEEP }) ] }),
  spacer(200),
  P("업비트 운영사 · 네이버파이낸셜 포괄적 주식교환 진행 중", { size: 22, color: "475569", align: AlignmentType.CENTER, after: 60 }),
  P("거래대금 사이클 하강 국면에서의 정상화 이익 기반 밸류에이션", { size: 22, color: "475569", align: AlignmentType.CENTER, after: 700 }),
  coverKpi,
  spacer(700),
  P("작성일 2026년 8월 20일", { size: 17, color: GREY, align: AlignmentType.CENTER, after: 50 }),
  P("기준 데이터: 2026년 반기보고서(2026.8.14 공시) 및 공개 보도자료", { size: 17, color: GREY, align: AlignmentType.CENTER, after: 50 }),
  P("본 문서는 공개 자료에 기반한 분석이며, 투자 권유 또는 매매 추천이 아닙니다.", { size: 17, color: GREY, align: AlignmentType.CENTER, after: 0 }),
  pbreak()
];

/* ---------------- 01 exec summary ---------------- */
const s1 = [
  H1("01", "Executive Summary"),
  RP([["두나무는 국내 1위 디지털자산 거래소 "],["업비트",{bold:true,color:DEEP}],
      ["를 운영하는 사업자로, 2026년 현재 "],["네이버파이낸셜과의 포괄적 주식교환",{bold:true,color:DEEP}],
      ["을 통해 네이버 그룹으로 편입되는 절차를 밟고 있다. 평가 시점 현재 두 가지 상반된 힘이 동시에 작용한다 — "],
      ["실적은 사이클 저점",{bold:true,color:DEEP}],["에 있고, "],["지배구조·규제 환경은 전환점",{bold:true,color:DEEP}],["에 있다."]],
      { after: 200 }),

  tbl([2410,2410,2409,2409], [
    { cells: [
      { t: "2026년 상반기 영업수익", align: AlignmentType.CENTER },
      { t: "2026년 상반기 영업이익", align: AlignmentType.CENTER },
      { t: "2025년 말 자본총계", align: AlignmentType.CENTER },
      { t: "업비트 거래대금 점유율", align: AlignmentType.CENTER } ], kind: "head" },
    { cells: [
      { t: "4,081억", align: AlignmentType.CENTER, size: 26, bold: true, color: DEEP },
      { t: "1,115억", align: AlignmentType.CENTER, size: 26, bold: true, color: DEEP },
      { t: "6.20조", align: AlignmentType.CENTER, size: 26, bold: true, color: DEEP },
      { t: "60.0%", align: AlignmentType.CENTER, size: 26, bold: true, color: DEEP } ] },
    { cells: [
      { t: "전년비 −49.1%", align: AlignmentType.CENTER, size: 15, color: RED },
      { t: "전년비 −79.7%", align: AlignmentType.CENTER, size: 15, color: RED },
      { t: "전년비 +5.4%", align: AlignmentType.CENTER, size: 15, color: GREEN },
      { t: "2026년 6월 기준", align: AlignmentType.CENTER, size: 15, color: GREY } ] }
  ]),
  spacer(160),

  H2("핵심 결론"),
  ...bullets([
    [["정상화 이익 기준 적정 기업가치는 10.9조원(주당 약 317,000원)",{bold:true,color:DEEP}],
     ["으로 산출된다. SOTP(영업가치 + 비영업자산) 방식에 Bear/Base/Bull 시나리오를 25:50:25로 가중한 값이며, 레인지는 9.5조~12.5조원이다."]],
    [["이는 2026년 4월 장외시장 시세(주당 302,000원, 시총 약 10.4조원) 및 재무적투자자(FI)들의 장부가 평가(11조~12조원 수준)와 "],
     ["사실상 수렴",{bold:true,color:DEEP}],["한다. 세 개의 독립적 관점이 10~12조원대에 모인다는 점이 본 평가의 신뢰 근거다."]],
    [["반면 ",{}],["네이버파이낸셜 주식교환 산정가액 15.1조원은 중심값 대비 약 39% 높다.",{bold:true,color:DEEP}],
     [" 이 갭은 (i) 원화 스테이블코인 사업권 옵션가치, (ii) 네이버 커머스·페이 트래픽과의 결합 시너지, (iii) 경영권 프리미엄이 선반영된 결과로 해석된다. 즉 "],
     ["산정가액은 \"현재 실적\"이 아니라 \"합병 이후 시나리오\"를 가격에 담고 있다.",{bold:true,color:DEEP}]],
    [["가장 큰 단일 변수는 실적이 아니라 "],["규제",{bold:true,color:DEEP}],
     ["다. 디지털자산기본법에 논의 중인 "],["거래소 대주주 지분 20% 상한",{bold:true,color:DEEP}],
     ["이 원안대로 도입되면 네이버파이낸셜이 두나무 지분 100%를 보유하는 구조 자체가 성립하지 않는다. 2026년 7월 규제합리화위원회의 완화 권고로 방향은 우호적으로 돌아섰으나, 입법 확정 전까지 딜 리스크는 해소되지 않는다."]]
  ]),
  spacer(120),

  callout("한 줄 요약", [
    ["두나무의 "],["본질가치는 약 11조원",{bold:true,color:DEEP}],["이고, "],
    ["합병가액 15.1조원은 스테이블코인·네이버 시너지라는 아직 실현되지 않은 옵션에 대한 선지급",{bold:true,color:DEEP}],
    ["이다. 따라서 두나무 지분에 대한 투자 판단은 \"업비트가 얼마를 버는가\"보다 "],
    ["\"디지털자산기본법이 어떻게 통과되는가\"",{bold:true,color:DEEP}],["에 더 크게 좌우된다."]
  ]),
  spacer(200),

  H2("투자 포인트 요약"),
  tbl([1350,4100,2700,1488], [
    { cells: [{t:"축"},{t:"현재 상태"},{t:"밸류에이션 함의"},{t:"방향"}], kind: "head" },
    { cells: [{t:"수익성",align:AlignmentType.LEFT},{t:"2분기 영업이익률 13.5%까지 하락 (2024년 68.5% → 2025년 55.8%)",align:AlignmentType.LEFT},{t:"고정비 레버리지 역전, 사이클 저점 확인",align:AlignmentType.LEFT},{t:"부정",align:AlignmentType.CENTER,bold:true,color:RED}] },
    { cells: [{t:"시장지위",align:AlignmentType.LEFT},{t:"업비트 점유율 60.0%, 빗썸 32.0% — 양강 92% 과점",align:AlignmentType.LEFT},{t:"시장 축소에도 점유율 방어, 회복 시 레버리지",align:AlignmentType.LEFT},{t:"긍정",align:AlignmentType.CENTER,bold:true,color:GREEN}] },
    { cells: [{t:"재무구조",align:AlignmentType.LEFT},{t:"자본총계 6.20조, 부채비율 112.4%로 개선, 순현금 구조",align:AlignmentType.LEFT},{t:"비영업자산이 시총의 약 40% — 하방 방어선",align:AlignmentType.LEFT},{t:"긍정",align:AlignmentType.CENTER,bold:true,color:GREEN}] },
    { cells: [{t:"수익 다변화",align:AlignmentType.LEFT},{t:"거래수수료 의존도 약 97%",align:AlignmentType.LEFT},{t:"단일 수익원 리스크, 멀티플 디스카운트 요인",align:AlignmentType.LEFT},{t:"부정",align:AlignmentType.CENTER,bold:true,color:RED}] },
    { cells: [{t:"지배구조",align:AlignmentType.LEFT},{t:"네이버파이낸셜 주식교환 2026.12.31로 2차 연기",align:AlignmentType.LEFT},{t:"완료 시 IPO 경로 확보, 무산 시 밸류 재산정",align:AlignmentType.LEFT},{t:"중립",align:AlignmentType.CENTER,bold:true,color:AMBER}] },
    { cells: [{t:"규제",align:AlignmentType.LEFT},{t:"대주주 지분 20% 상한 논의 / 규제합리화위 완화 권고",align:AlignmentType.LEFT},{t:"딜 성립 여부를 결정하는 최대 변수",align:AlignmentType.LEFT},{t:"중립",align:AlignmentType.CENTER,bold:true,color:AMBER}] },
    { cells: [{t:"소송",align:AlignmentType.LEFT},{t:"FIU 영업 일부정지 처분 취소 1심 승소 (2026.4)",align:AlignmentType.LEFT},{t:"최악 시나리오 제거, 단 금융위 항소 중",align:AlignmentType.LEFT},{t:"긍정",align:AlignmentType.CENTER,bold:true,color:GREEN}] }
  ]),
  pbreak()
];

/* ---------------- 02 business ---------------- */
const s2 = [
  H1("02", "사업 구조와 시장 지위"),
  H2("2.1 수익 모델 — 단일 엔진 구조"),
  RP([["두나무의 연결 영업수익은 "],["약 97%가 업비트 거래수수료",{bold:true,color:DEEP}],
      ["에서 발생한다. 이는 두나무 손익이 사실상 "],["국내 원화마켓 거래대금의 1차 함수",{bold:true,color:DEEP}],
      ["임을 의미한다. 거래대금이 절반으로 줄면 매출도 절반이 되지만, 인건비·전산운영비·마케팅비 등 고정비는 그만큼 줄지 않기 때문에 "],
      ["영업이익은 매출보다 훨씬 빠르게 훼손",{bold:true,color:DEEP}],
      ["된다. 2026년 상반기가 정확히 그 구간이다 — 매출은 49.1% 감소했는데 영업이익은 79.7% 감소했다."]], { after: 160 }),
  RP([["보조 사업으로는 비상장주식 거래 플랫폼 "],["증권플러스 비상장",{bold:true,color:DEEP}],
      [", 국내·해외주식 플랫폼 "],["증권플러스",{bold:true,color:DEEP}],[", 법인 대상 "],["업비트 커스터디",{bold:true,color:DEEP}],
      [", Web3 인프라 브랜드 "],["기와",{bold:true,color:DEEP}],[", "],["업비트 NFT",{bold:true,color:DEEP}],
      [" 등이 있으나, 현 시점에서 연결 손익에 의미 있게 기여하는 수준은 아니다. 다만 합병 이후 "],
      ["원화 스테이블코인",{bold:true,color:DEEP}],
      [" 사업이 더해질 경우 처음으로 \"거래수수료가 아닌\" 구조적 수익원이 생긴다는 점에서, 이는 밸류에이션상 옵션가치로 다뤄야 한다."]], { after: 200 }),

  H2("2.2 시장 지위 — 축소되는 파이 안에서의 과점"),
  tbl([3300,2100,4238], [
    { cells: [{t:"지표"},{t:"수치"},{t:"시점 / 비고"}], kind: "head" },
    { cells: [{t:"업비트 거래대금 점유율",align:AlignmentType.LEFT},{t:"60.0%"},{t:"2026년 6월, 코인게코 기준",align:AlignmentType.LEFT}] },
    { cells: [{t:"빗썸 점유율",align:AlignmentType.LEFT},{t:"32.0%"},{t:"양강 합산 92% 이상",align:AlignmentType.LEFT}] },
    { cells: [{t:"코인원 점유율",align:AlignmentType.LEFT},{t:"6.2%"},{t:"3위권 이하 존재감 미미",align:AlignmentType.LEFT}] },
    { cells: [{t:"국내 5대 거래소 2분기 거래대금",align:AlignmentType.LEFT},{t:"1,464억 달러"},{t:"전년 동기 2,897억 달러 대비 −49.5%",align:AlignmentType.LEFT}], kind:"hl" },
    { cells: [{t:"글로벌 거래소 순위",align:AlignmentType.LEFT},{t:"30위권"},{t:"한때 세계 2위 → 국내 시장 위축 반영",align:AlignmentType.LEFT}] }
  ]),
  cap("출처: 코인게코, 이투데이, 비즈워치 (2026년)"),

  callout("구조적 관전 포인트 — 점유율은 지켰지만 파이가 반으로 줄었다", [
    ["업비트는 국내 과점 지위를 유지하고 있으나, "],["시장 자체가 1년 만에 절반",{bold:true,color:DEEP}],
    ["이 되었다. 거래소 간 "],["수수료 방어전",{bold:true,color:DEEP}],["과 "],["신규 코인 상장 경쟁",{bold:true,color:DEEP}],
    ["이 격화되고 있어, 향후 회복 국면에서도 실효 수수료율(take rate) 하락 압력이 병존한다. 즉 "],
    ["거래대금 회복 = 이익 회복",{bold:true,color:DEEP}],["이 과거만큼 선형적이지 않을 수 있다."]
  ], true),
  spacer(200),

  H2("2.3 스테이블코인 — 점유율 구도가 다른 유일한 영역"),
  RP([["주목할 점은 스테이블코인 거래 시장에서는 기존 구도가 깨진다는 것이다. 2026년 6월 기준 일평균 스테이블코인 거래대금 1위는 "],
      ["코인원(845.8억원, 34.8%)",{bold:true,color:DEEP}],
      ["으로, 업비트의 절대 우위가 성립하지 않는다. 원화 스테이블코인이 제도화될 경우 업비트의 60% 점유율이 그대로 이전되지 않을 가능성을 시사하며, 이는 후술할 Bull 시나리오의 실현 확률을 낮추는 근거가 된다."]]),
  pbreak()
];

/* ---------------- 03 financials ---------------- */
const s3 = [
  H1("03", "재무 실적 분석"),
  H2("3.1 연간 실적 추이"),
  tbl([2438,1440,1440,1440,1440,1440], [
    { cells: [{t:"연결 기준 (억원)"},{t:"2024"},{t:"2025"},{t:"2026E"},{t:"2025 YoY"},{t:"2026E YoY"}], kind:"head" },
    { cells: [{t:"영업수익(매출)",align:AlignmentType.LEFT},{t:"17,316"},{t:"15,578"},{t:"8,200"},{t:"−10.0%",color:RED},{t:"−47.4%",color:RED}] },
    { cells: [{t:"영업이익",align:AlignmentType.LEFT},{t:"11,863"},{t:"8,693"},{t:"2,300"},{t:"−26.7%",color:RED},{t:"−73.5%",color:RED}] },
    { cells: [{t:"당기순이익",align:AlignmentType.LEFT},{t:"9,838"},{t:"7,089"},{t:"2,200"},{t:"−27.9%",color:RED},{t:"−69.0%",color:RED}] },
    { cells: [{t:"영업이익률",align:AlignmentType.LEFT},{t:"68.5%"},{t:"55.8%"},{t:"28.0%"},{t:"−12.7%p",color:RED},{t:"−27.8%p",color:RED}], kind:"hl" },
    { cells: [{t:"주당 배당금(원)",align:AlignmentType.LEFT},{t:"11,709"},{t:"5,827"},{t:"–"},{t:"−50.2%",color:RED},{t:"–"}] },
    { cells: [{t:"배당성향",align:AlignmentType.LEFT},{t:"40.6%"},{t:"27.9%"},{t:"–"},{t:"−12.7%p",color:RED},{t:"–"}] }
  ]),
  cap("2026E는 상반기 실적의 연환산 및 하반기 소폭 회복을 가정한 본 리포트 추정치. 2023년 당기순이익은 배당성향 12.37% 역산 기준 약 8,084억원."),

  H2("3.2 분기 실적 — 하강의 기울기"),
  tbl([1958,1280,1280,1280,1280,1280,1280], [
    { cells: [{t:"억원"},{t:"1Q25"},{t:"2Q25"},{t:"3Q25"},{t:"4Q25"},{t:"1Q26"},{t:"2Q26"}], kind:"head" },
    { cells: [{t:"영업수익",align:AlignmentType.LEFT},{t:"5,162"},{t:"2,857"},{t:"3,859"},{t:"3,700"},{t:"2,346"},{t:"1,735"}] },
    { cells: [{t:"영업이익",align:AlignmentType.LEFT},{t:"3,963"},{t:"1,528"},{t:"2,353"},{t:"849"},{t:"880"},{t:"235"}] },
    { cells: [{t:"당기순이익",align:AlignmentType.LEFT},{t:"3,205"},{t:"977"},{t:"2,390"},{t:"517"},{t:"695"},{t:"389"}] },
    { cells: [{t:"영업이익률",align:AlignmentType.LEFT},{t:"76.8%"},{t:"53.5%"},{t:"61.0%"},{t:"22.9%"},{t:"37.5%"},{t:"13.5%",color:RED}], kind:"hl" }
  ]),
  cap("3Q25·1H26 공시치를 기준으로 나머지 분기를 차감 산출. 2Q26 영업이익은 전년 동기 대비 약 85% 감소."),

  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
    children: [ new ImageRun({ type: "png",
      data: fs.readFileSync(__dirname + "/../assets/dunamu-quarterly-chart.png"),
      transformation: { width: 600, height: 208 } }) ] }),
  cap("[그림 1] 두나무 분기별 영업수익 및 영업이익 추이 — 2Q26 영업이익률 13.5%로 사이클 저점 근접"),

  pbreak(),
  H2("3.3 재무상태 — 밸류에이션의 하방 방어선"),
  tbl([3438,2100,2100,2000], [
    { cells: [{t:"항목"},{t:"2024년 말"},{t:"2025년 말"},{t:"증감"}], kind:"head" },
    { cells: [{t:"자본총계",align:AlignmentType.LEFT},{t:"5조 8,852억"},{t:"6조 2,021억"},{t:"+5.4%",color:GREEN}] },
    { cells: [{t:"예수부채(고객 예치금)",align:AlignmentType.LEFT},{t:"8조 532억"},{t:"5조 7,833억"},{t:"−28.2%",color:RED}] },
    { cells: [{t:"부채비율",align:AlignmentType.LEFT},{t:"160.3%"},{t:"112.4%"},{t:"−47.9%p",color:GREEN}] },
    { cells: [{t:"고유 보유 가상자산 (장부가)",align:AlignmentType.LEFT},{t:"2조 5,495억"},{t:"2조 2,564억"},{t:"−11.5%",color:RED}], kind:"hl" },
    { cells: [{t:"    └ 비트코인 장부가",align:AlignmentType.LEFT},{t:"2조 3,945억"},{t:"2조 1,359억"},{t:"−10.8%",color:RED}] },
    { cells: [{t:"    └ 비트코인 보유수량",align:AlignmentType.LEFT},{t:"16,839개"},{t:"16,643개"},{t:"−196개",color:RED}] }
  ]),
  cap("고객 위탁 가상자산은 재무상태표에 인식되지 않으며, 고유 가상자산은 무형자산으로 분류. BTC 편중도 약 95%."),

  callout("숨은 평가손 — 보유 비트코인의 시가 재평가", [
    ["2025년 말 BTC 장부가는 개당 약 1억 2,830만원(약 $91,000 수준)에 형성되어 있다. 2026년 8월 현재 BTC 시세 약 "],
    ["$68,266",{bold:true,color:DEEP}],["(원달러 약 1,410원 적용 시 개당 약 9,630만원)을 대입하면 보유 16,643개의 시가는 "],
    ["약 1조 6,000억원",{bold:true,color:DEEP}],["으로, 장부가 대비 "],["약 5,400억원의 평가 하락",{bold:true,color:DEEP}],
    ["이 잠재해 있다. 본 리포트의 비영업자산 산정에는 이 시가 기준을 반영했다."]
  ], true),
  pbreak()
];

/* ---------------- 04 ownership ---------------- */
const s4 = [
  H1("04", "지분구조와 실제 거래 사례"),
  H2("4.1 주주 구성의 3단 변화"),
  RP([["2026년 상반기 두나무 주주명부는 크게 재편되었다. "],["카카오 계열이 사실상 엑시트",{bold:true,color:DEEP}],
      ["하고, 그 자리를 "],["전통 금융자본(하나금융·한화·삼성)",{bold:true,color:DEEP}],
      ["이 채웠다. 카카오인베스트먼트는 극초기 투자 대비 약 500배 수준의 회수를 기록한 것으로 알려졌다."]], { after: 180 }),
  tbl([3300,1800,4538], [
    { cells: [{t:"주주"},{t:"지분율"},{t:"비고"}], kind:"head" },
    { cells: [{t:"송치형 회장",align:AlignmentType.LEFT},{t:"25.6%"},{t:"창업자 · 최대주주",align:AlignmentType.LEFT}] },
    { cells: [{t:"김형년 부회장",align:AlignmentType.LEFT},{t:"13.1%"},{t:"공동창업자",align:AlignmentType.LEFT}] },
    { cells: [{t:"한화투자증권",align:AlignmentType.LEFT},{t:"9.84%"},{t:"구주 추가 매입으로 3대 주주 등극 (2026.5)",align:AlignmentType.LEFT}] },
    { cells: [{t:"우리기술투자",align:AlignmentType.LEFT},{t:"7.20%"},{t:"초기 재무적투자자",align:AlignmentType.LEFT}] },
    { cells: [{t:"하나은행(하나금융지주)",align:AlignmentType.LEFT},{t:"6.55%"},{t:"신규 진입 (2026.5)",align:AlignmentType.LEFT}] },
    { cells: [{t:"카카오 계열",align:AlignmentType.LEFT},{t:"4.03%"},{t:"14.45% 매각 후 잔여 지분",align:AlignmentType.LEFT}] },
    { cells: [{t:"삼성 계열 3사",align:AlignmentType.LEFT},{t:"약 4%"},{t:"6,128억원 투자",align:AlignmentType.LEFT}] }
  ]),
  cap("2026년 5월 이후 기준. 창업자 2인 합산 38.7%로 경영권은 안정적."),

  H2("4.2 실제 거래가격이 말하는 것 — 가장 강력한 밸류에이션 증거"),
  RP([["비상장사 평가에서 "],["실제 체결된 대규모 지분 거래",{bold:true,color:DEEP}],
      ["는 어떤 모델보다 우선하는 증거다. 2025년 말~2026년 상반기에 걸쳐 두나무 지분은 "],
      ["일관되게 주당 약 43.9만원",{bold:true,color:DEEP}],["에 거래되었다."]], { after: 180 }),
  tbl([1500,3200,1200,1800,1938], [
    { cells: [{t:"시점"},{t:"거래"},{t:"지분율"},{t:"거래금액"},{t:"내재 기업가치"}], kind:"head" },
    { cells: [{t:"2025.11.26",align:AlignmentType.CENTER},{t:"네이버파이낸셜 주식교환 비율 확정",align:AlignmentType.LEFT},{t:"100%"},{t:"–"},{t:"15조 1,000억",bold:true,color:DEEP}] },
    { cells: [{t:"2026.5",align:AlignmentType.CENTER},{t:"카카오 보유 구주 블록딜 (하나금융·한화증권·삼성 3사 인수)",align:AlignmentType.LEFT},{t:"14.45%"},{t:"2조 2,134억"},{t:"15조 3,200억",bold:true,color:DEEP}] },
    { cells: [{t:"2026.5",align:AlignmentType.CENTER},{t:"삼성 계열 3사 지분 취득",align:AlignmentType.LEFT},{t:"약 4%"},{t:"6,128억"},{t:"15조 3,200억",bold:true,color:DEEP}] },
    { cells: [{t:"2026.4",align:AlignmentType.CENTER},{t:"장외시장 시세 (증권플러스 비상장)",align:AlignmentType.LEFT},{t:"–"},{t:"주당 302,000원"},{t:"약 10조 4,000억",bold:true}], kind:"hl" },
    { cells: [{t:"2026.4",align:AlignmentType.CENTER},{t:"FI 장부가 기준 평가 (우리기술투자·한화투자증권)",align:AlignmentType.LEFT},{t:"–"},{t:"–"},{t:"11조 ~ 12조",bold:true,color:DEEP}] }
  ]),
  cap("주식교환 산정가액 주당 439,252원 = 네이버파이낸셜 2.54주(주당 122,780원). 기업가치 비율 1 : 3.06."),

  callout("핵심 관찰 — 시장에는 두 개의 가격이 존재한다", [
    ["전략적·경영권 거래는 15.1조~15.3조",{bold:true,color:DEEP}],["에서 일관되게 체결되는 반면, "],
    ["소액 유동성 시장(장외)과 회계상 공정가치는 10조~12조",{bold:true,color:DEEP}],["를 가리킨다. 약 "],
    ["3조~5조원의 갭",{bold:true,color:DEEP}],["이 경영권 프리미엄 + 합병 시너지 옵션가치에 해당하며, 이 갭을 인정할 것인지가 본 평가의 핵심 판단이다."]
  ]),
  pbreak()
];

/* ---------------- 05 valuation ---------------- */
const s5 = [
  H1("05", "밸류에이션"),
  H2("5.1 방법론 선택"),
  RP([["두나무는 (i) 이익 변동성이 극단적으로 크고, (ii) 자본총계의 상당 부분이 영업과 무관한 현금·가상자산으로 구성되어 있다. 따라서 단순 P/E 적용은 부적절하다. 본 리포트는 "],
      ["SOTP(Sum of the Parts)",{bold:true,color:DEEP}],[" 구조를 채택한다."]], { after: 160 }),
  callout("평가식",
    [["지분가치 = 거래소 영업가치(정상화 NOPAT × 목표배수) + 비영업자산(순현금 + 고유 가상자산 시가 × 할인)",{bold:true,color:DEEP}]],
    false,
    "\"정상화 이익\"은 강세장(2024)과 약세장(2026)을 함께 반영한 사이클 평균 개념이다. 최근 4개년 영업이익 실적: 2023년 약 9,000억 → 2024년 11,863억 → 2025년 8,693억 → 2026E 2,300억."),
  spacer(200),

  H2("5.2 비영업자산 산정"),
  tbl([4300,1800,3538], [
    { cells: [{t:"항목"},{t:"금액(조원)"},{t:"근거"}], kind:"head" },
    { cells: [{t:"고유 보유 가상자산 (시가 기준)",align:AlignmentType.LEFT},{t:"1.71"},{t:"BTC 16,643개 시가 + 기타 코인",align:AlignmentType.LEFT}] },
    { cells: [{t:"    └ 변동성·환금성 할인 20% 적용 후",align:AlignmentType.LEFT},{t:"1.37"},{t:"무형자산 분류, 단일자산 편중 95%",align:AlignmentType.LEFT}] },
    { cells: [{t:"자체 순현금 및 투자자산 (추정)",align:AlignmentType.LEFT},{t:"3.00"},{t:"자본총계에서 가상자산·영업자산 차감 추정",align:AlignmentType.LEFT}] },
    { cells: [{t:"비영업자산 합계 (Base)",align:AlignmentType.LEFT},{t:"4.30"},{t:"Bear 3.8 / Bull 4.7 적용",align:AlignmentType.LEFT}], kind:"tot" }
  ]),
  cap("고객 예치금(예수부채 5.78조)은 대응 자산과 상계되어 기업가치에 포함하지 않음. 자체 순현금은 공시 세부 항목 미공개로 추정치이며, 본 평가의 주요 불확실 요인."),

  H2("5.3 시나리오별 평가"),
  tbl([1500,1350,1350,880,1080,1080,1200,1198], [
    { cells: [{t:"시나리오"},{t:"정상화 영업이익"},{t:"NOPAT (세율 22%)"},{t:"적용 배수"},{t:"영업가치"},{t:"비영업자산"},{t:"지분가치"},{t:"주당가치"}], kind:"head" },
    { cells: [{t:"Bear (25%)",align:AlignmentType.LEFT,bold:true},{t:"4,000억"},{t:"3,120억"},{t:"8.0x"},{t:"2.5조"},{t:"3.8조"},{t:"6.3조",bold:true},{t:"183,000원"}] },
    { cells: [{t:"Base (50%)",align:AlignmentType.LEFT,bold:true},{t:"7,000억"},{t:"5,460억"},{t:"11.0x"},{t:"6.0조"},{t:"4.3조"},{t:"10.3조",bold:true},{t:"300,000원"}], kind:"hl" },
    { cells: [{t:"Bull (25%)",align:AlignmentType.LEFT,bold:true},{t:"11,000억"},{t:"8,580억"},{t:"14.0x"},{t:"12.0조"},{t:"4.7조"},{t:"16.7조",bold:true},{t:"486,000원"}] },
    { cells: [{t:"확률가중 평균",align:AlignmentType.LEFT},{t:"25 : 50 : 25 가중",align:AlignmentType.CENTER,span:5},{t:"10.9조"},{t:"317,000원"}], kind:"tot" }
  ]),
  cap("발행주식수 약 3,440만주 기준 (배당총액 ÷ 주당배당금 역산 및 주식교환 산정가액 역산으로 교차 검증)."),

  P("시나리오 가정", { bold: true, size: 19, color: "334155", before: 100, after: 80 }),
  ...bullets([
    [["Bear",{bold:true,color:DEEP}],[" — 거래대금이 현 수준에서 고착. 수수료 경쟁으로 take rate 추가 하락. 스테이블코인 사업권 확보 실패 또는 코인원·빗썸에 주도권 분산. 대주주 지분 규제로 합병 무산. 배수 8배는 성장이 멈춘 단일 수익원 사업에 대한 하한 배수."]],
    [["Base",{bold:true,color:DEEP}],[" — 2027~2028년 사이클 회복으로 거래대금이 2025년 수준의 70~80%까지 복귀. 점유율 60% 유지. 스테이블코인은 참여하되 손익 기여는 제한적. 합병은 완료되나 IPO는 중장기 과제. 배수 11배는 코인베이스(P/B 2.94x, LTM 적자) 대비 비상장 유동성 할인을 반영한 수준."]],
    [["Bull",{bold:true,color:DEEP}],[" — 디지털자산기본법 통과 + 원화 스테이블코인 발행 참여 + 국내 현물 ETF 도입. 네이버 커머스·페이 트래픽과 결합해 수익원이 수수료 외로 확장. 네이버파이낸셜 IPO 가시화로 유동성 할인 소멸. "],["이 경우에만 15.1조 산정가액이 정당화된다.",{bold:true,color:DEEP}]]
  ]),
  spacer(160),

  H2("5.4 민감도 분석"),
  tbl([2438,1440,1440,1440,1440,1440], [
    { cells: [{t:"정상화 영업이익 ＼ 배수"},{t:"8.0x"},{t:"10.0x"},{t:"11.0x"},{t:"12.0x"},{t:"14.0x"}], kind:"head" },
    { cells: [{t:"4,000억",align:AlignmentType.LEFT},{t:"6.8조"},{t:"7.4조"},{t:"7.7조"},{t:"8.0조"},{t:"8.7조"}] },
    { cells: [{t:"5,500억",align:AlignmentType.LEFT},{t:"7.7조"},{t:"8.6조"},{t:"9.0조"},{t:"9.4조"},{t:"10.3조"}] },
    { cells: [{t:"7,000억",align:AlignmentType.LEFT},{t:"8.7조"},{t:"9.8조"},{t:"10.3조",color:DEEP},{t:"10.8조"},{t:"12.0조"}], kind:"hl" },
    { cells: [{t:"9,000억",align:AlignmentType.LEFT},{t:"9.9조"},{t:"11.3조"},{t:"12.0조"},{t:"12.7조"},{t:"14.1조"}] },
    { cells: [{t:"11,000억",align:AlignmentType.LEFT},{t:"11.2조"},{t:"12.9조"},{t:"13.7조"},{t:"14.6조"},{t:"16.3조"}] }
  ]),
  cap("비영업자산 4.3조 고정 가정. 산정가액 15.1조에 도달하려면 정상화 영업이익 1.1조원 + 배수 12~13배가 동시에 필요 — 2024년 최호황(1.19조) 수준의 이익이 항구적으로 유지된다는 가정과 같다."),

  H2("5.5 상대가치 교차검증"),
  tbl([2500,1600,1600,1600,2338], [
    { cells: [{t:"배수"},{t:"산정가액 15.1조"},{t:"본 평가 10.9조"},{t:"장외시세 10.4조"},{t:"코인베이스 비교"}], kind:"head" },
    { cells: [{t:"P/E (2025 실적)",align:AlignmentType.LEFT},{t:"21.3x"},{t:"15.4x",bold:true},{t:"14.7x"},{t:"LTM 순손실 −$9.9억, 산정 불가",align:AlignmentType.LEFT}] },
    { cells: [{t:"P/E (2026E)",align:AlignmentType.LEFT},{t:"68.6x"},{t:"49.5x",bold:true},{t:"47.3x"},{t:"사이클 저점 기준, 참고 제한",align:AlignmentType.LEFT}] },
    { cells: [{t:"P/B (2025년 말 자본)",align:AlignmentType.LEFT},{t:"2.43x"},{t:"1.76x",bold:true},{t:"1.68x"},{t:"2.94x (2026년 2분기)",align:AlignmentType.LEFT}], kind:"hl" },
    { cells: [{t:"P/S (2025 매출)",align:AlignmentType.LEFT},{t:"9.69x"},{t:"7.0x",bold:true},{t:"6.7x"},{t:"약 6.6x (시총 $397억 ÷ 매출 $60.4억)",align:AlignmentType.LEFT}] }
  ]),
  cap("코인베이스: 2026년 8월 기준 시가총액 약 397억 달러, LTM 매출 60.4억 달러, 2026년 2분기 순이익률 −15.7%."),
  RP([["본 평가값 10.9조원은 코인베이스 대비 "],["P/B 40% 할인, P/S 6% 프리미엄",{bold:true,color:DEEP}],
      [" 수준이다. 할인 요인은 비상장 유동성 부재·단일 국가 시장 집중·수수료 의존도 97%·대주주 규제 불확실성이며, 프리미엄 요인은 "],
      ["흑자 유지(코인베이스는 LTM 적자)",{bold:true,color:DEEP}],["와 "],["60% 과점 지위",{bold:true,color:DEEP}],
      ["다. 두 방향의 조정이 상쇄되어 결과적으로 합리적 위치에 놓인다."]]),
  pbreak()
];

/* ---------------- 06 merger ---------------- */
const s6 = [
  H1("06", "네이버파이낸셜 주식교환 — 딜 구조와 리스크"),
  H2("6.1 거래 개요"),
  tbl([2500,7138], [
    { cells: [{t:"항목"},{t:"내용"}], kind:"head" },
    { cells: [{t:"방식",align:AlignmentType.LEFT},{t:"포괄적 주식교환 — 두나무는 네이버파이낸셜의 100% 자회사가 됨",align:AlignmentType.LEFT}] },
    { cells: [{t:"교환비율",align:AlignmentType.LEFT},{t:"네이버파이낸셜 1 : 두나무 2.54 (두나무 1주 → 네이버파이낸셜 2.54주)",align:AlignmentType.LEFT}] },
    { cells: [{t:"산정 주가",align:AlignmentType.LEFT},{t:"두나무 439,252원 / 네이버파이낸셜 122,780원",align:AlignmentType.LEFT}] },
    { cells: [{t:"기업가치",align:AlignmentType.LEFT},{t:"두나무 15조 1,000억 / 네이버파이낸셜 4조 9,000억 (비율 1 : 3.06)",align:AlignmentType.LEFT}] },
    { cells: [{t:"합병 후 규모",align:AlignmentType.LEFT},{t:"약 20조원 — 커머스·페이·금융·가상자산 통합 플랫폼",align:AlignmentType.LEFT}], kind:"hl" },
    { cells: [{t:"일정",align:AlignmentType.LEFT},{t:"당초 2026.9.30 → 2026.12.31로 2차 연기",align:AlignmentType.LEFT}] },
    { cells: [{t:"후속 계획",align:AlignmentType.LEFT},{t:"교환 완료 후 1년 내 IPO위원회 구성, 최대 7년 내 네이버파이낸셜 상장 목표",align:AlignmentType.LEFT}] },
    { cells: [{t:"선행 조건",align:AlignmentType.LEFT},{t:"공정위 기업결합 승인, 네이버파이낸셜 대주주 변경 승인, 두나무 주요주주 변경 신고",align:AlignmentType.LEFT}] }
  ]),
  spacer(120),

  H2("6.2 지연 사유와 규제 변수"),
  RP([["주식교환이 두 차례 연기된 직접적 원인은 실사나 가격 이견이 아니라 "],["입법 불확실성",{bold:true,color:DEEP}],
      ["이다. 디지털자산기본법에는 "],["거래소 대주주 지분 상한",{bold:true,color:DEEP}],
      [" 도입이 논의되고 있으며, 검토 중인 안은 다음과 같다."]], { after: 100 }),
  ...bullets([
    [["특수관계인 포함 "],["개인 20% 상한",{bold:true,color:DEEP}],[", 금융위 승인 법인 "],["34% 상한",{bold:true,color:DEEP}]],
    "업비트·빗썸에 최소 3년, 코인원·코빗·고팍스에 최대 6년의 유예기간 부여 검토"
  ]),
  RP([["이 규정이 원안대로 시행되면 "],["네이버파이낸셜의 두나무 100% 보유 구조가 원천적으로 불가능",{bold:true,color:DEEP}],
      ["해지고, 동시에 송치형 회장의 25.6% 지분도 상한을 초과한다. 다만 2026년 7월 "],
      ["규제합리화위원회가 대주주 적격성 규제 개선을 권고",{bold:true,color:DEEP}],
      ["하면서 방향은 완화 쪽으로 선회했고, 대주주 심사를 특금법이 아닌 디지털자산기본법 체계로 이관하는 방안이 논의되고 있다."]], { before: 100, after: 180 }),

  callout("추가 변수 — 한국은행의 '51% 룰'", [
    ["한국은행은 원화 스테이블코인 발행 컨소시엄에서 "],["은행이 51% 이상 지분을 보유",{bold:true,color:DEEP}],
    ["해야 한다는 입장을 고수하고 있다. 이 안이 관철되면 네이버·두나무 연합은 스테이블코인 사업에서 "],
    ["주도권이 아닌 소수지분 참여자",{bold:true,color:DEEP}],
    ["가 된다. Bull 시나리오의 핵심 전제가 무너지는 지점이며, 하나금융이 6.55% 주주로 합류한 배경도 이 규제 지형과 무관하지 않다. 나아가 발행된 원화 스테이블코인을 "],
    ["업비트에 상장",{bold:true,color:DEEP}],["하는 것 자체가 이해상충 이슈로 제약될 수 있다는 관측도 병존한다."]
  ], true),
  spacer(200),

  H2("6.3 두나무 주주 관점의 손익"),
  RP([["기존 두나무 주주(특히 창업자 2인 및 FI)에게 이 거래는 "],["15.1조 밸류로 유동성 있는 자산으로 전환",{bold:true,color:DEEP}],
      ["하는 기회다. 장외시세 10.4조 대비 약 45% 높은 가격이며, 상장 경로까지 확보된다. 반대로 네이버 주주 관점에서는 "],
      ["사이클 저점의 자산을 고점 밸류로 인수",{bold:true,color:DEEP}],
      ["하는 구도이므로, 시너지 실현 여부가 정당화의 전제가 된다."]]),
  pbreak()
];

/* ---------------- 07 risk ---------------- */
const s7 = [
  H1("07", "리스크 및 촉매"),
  H2("7.1 주요 리스크"),
  tbl([2200,4038,1200,2200], [
    { cells: [{t:"리스크"},{t:"내용"},{t:"영향도"},{t:"밸류 영향"}], kind:"head" },
    { cells: [{t:"대주주 지분 규제",align:AlignmentType.LEFT},{t:"거래소 대주주 20% 상한 도입 시 100% 자회사 편입 구조 불성립",align:AlignmentType.LEFT},{t:"최상",align:AlignmentType.CENTER,bold:true,color:RED},{t:"딜 무산 → Bear",align:AlignmentType.LEFT}] },
    { cells: [{t:"거래대금 구조적 축소",align:AlignmentType.LEFT},{t:"국내 5대 거래소 2분기 거래대금 전년비 −49.5%, 회복 시점 불투명",align:AlignmentType.LEFT},{t:"상",align:AlignmentType.CENTER,bold:true,color:RED},{t:"정상화 이익 하향",align:AlignmentType.LEFT}] },
    { cells: [{t:"수수료 의존 97%",align:AlignmentType.LEFT},{t:"단일 수익원, 수수료 방어전으로 take rate 하락 압력",align:AlignmentType.LEFT},{t:"상",align:AlignmentType.CENTER,bold:true,color:RED},{t:"목표배수 하향",align:AlignmentType.LEFT}] },
    { cells: [{t:"주식교환 재연기·무산",align:AlignmentType.LEFT},{t:"2026.9.30 → 12.31 2차 연기, 추가 연기 또는 철회 가능성 명시",align:AlignmentType.LEFT},{t:"중상",align:AlignmentType.CENTER,bold:true,color:AMBER},{t:"프리미엄 소멸",align:AlignmentType.LEFT}] },
    { cells: [{t:"보유 BTC 평가손",align:AlignmentType.LEFT},{t:"BTC 16,643개, 2025년 말 장부가 대비 약 5,400억원 평가 하락 잠재",align:AlignmentType.LEFT},{t:"중",align:AlignmentType.CENTER,bold:true,color:AMBER},{t:"비영업자산 −0.5조",align:AlignmentType.LEFT}] },
    { cells: [{t:"FIU 제재 항소심",align:AlignmentType.LEFT},{t:"1심 승소했으나 금융위 즉각 항소, 2심 결과에 따라 영업정지 재현 가능",align:AlignmentType.LEFT},{t:"중",align:AlignmentType.CENTER,bold:true,color:AMBER},{t:"일시적 매출 훼손",align:AlignmentType.LEFT}] },
    { cells: [{t:"스테이블코인 점유율",align:AlignmentType.LEFT},{t:"스테이블코인 거래는 코인원 34.8% 1위 — 업비트 우위 미확보",align:AlignmentType.LEFT},{t:"중",align:AlignmentType.CENTER,bold:true,color:AMBER},{t:"Bull 확률 하향",align:AlignmentType.LEFT}] },
    { cells: [{t:"입법 일정 지연",align:AlignmentType.LEFT},{t:"디지털자산기본법 논의가 지방선거 이후로 순연, 불확실성 장기화",align:AlignmentType.LEFT},{t:"중",align:AlignmentType.CENTER,bold:true,color:AMBER},{t:"할인율 상승",align:AlignmentType.LEFT}] }
  ]),
  spacer(160),

  H2("7.2 촉매 (Re-rating Triggers)"),
  ...bullets([
    [["주식교환 완료 (2026년 12월 31일 목표)",{bold:true,color:DEEP}],[" — 딜 리스크 해소 시 장외시세와 산정가액의 갭이 축소되는 방향으로 재평가. 가장 임박한 촉매."]],
    [["디지털자산기본법 통과 및 대주주 규제 완화 확정",{bold:true,color:DEEP}],[" — 규제 할인 제거. Bull 시나리오 진입 조건."]],
    [["원화 스테이블코인 발행 인가 획득",{bold:true,color:DEEP}],[" — 수수료 외 첫 구조적 수익원. 다만 '51% 룰' 향방에 종속."]],
    [["국내 가상자산 현물 ETF 도입",{bold:true,color:DEEP}],[" — 기관 자금 유입 경로 확보, 거래대금 저변 확대."]],
    [["네이버파이낸셜 IPO 가시화",{bold:true,color:DEEP}],[" — 비상장 유동성 할인 소멸. 다만 최대 7년의 장기 과제."]],
    [["거래대금 반등",{bold:true,color:DEEP}],[" — 매출 대비 이익 탄력이 크므로 회복 국면 진입 시 이익 회복 속도는 빠름."]]
  ]),
  pbreak()
];

/* ---------------- 08 conclusion ---------------- */
const s8 = [
  H1("08", "결론"),
  tbl([3200,2200,4238], [
    { cells: [{t:"적정 기업가치 (중심값)",align:AlignmentType.LEFT},{t:"10.9조원"},{t:"레인지 9.5조 ~ 12.5조원",align:AlignmentType.LEFT}], kind:"tot" },
    { cells: [{t:"적정 주당가치",align:AlignmentType.LEFT},{t:"317,000원"},{t:"발행주식 약 3,440만주 기준",align:AlignmentType.LEFT}], kind:"hl" },
    { cells: [{t:"주식교환 산정가액 대비",align:AlignmentType.LEFT},{t:"−28%",color:RED,bold:true},{t:"산정가액 15.1조 / 주당 439,252원",align:AlignmentType.LEFT}] },
    { cells: [{t:"장외시세 대비",align:AlignmentType.LEFT},{t:"+5%",color:GREEN,bold:true},{t:"장외 10.4조 / 주당 302,000원 (2026.4)",align:AlignmentType.LEFT}] }
  ]),
  spacer(200),
  RP([["두나무는 "],["훌륭한 사업을 가진 회사가 최악의 사이클을 지나고 있는",{bold:true,color:DEEP}],
      [" 전형적 사례다. 60%의 과점 점유율, 순현금 재무구조, 적자 없이 사이클을 통과하는 원가구조는 모두 견고하다. 문제는 그 사업이 "],
      ["거래대금이라는 단 하나의 변수",{bold:true,color:DEEP}],["에 97% 의존한다는 것이고, 그 변수가 1년 만에 반토막 났다는 것이다."]], { after: 160 }),
  RP([["본 평가는 사이클 저점 실적(2026E 영업이익 2,300억)이 아니라 "],["정상화 이익(7,000억)",{bold:true,color:DEEP}],
      ["을 기준으로 삼았다. 그럼에도 10.9조원이라는 결과는 네이버파이낸셜 산정가액 15.1조원에 "],
      ["28% 미치지 못한다",{bold:true,color:DEEP}],[". 이 갭은 분석의 오류가 아니라, "],
      ["산정가액이 담고 있는 옵션가치의 크기",{bold:true,color:DEEP}],
      ["다 — 원화 스테이블코인 사업권, 네이버 트래픽 결합, 그리고 경영권."]], { after: 160 }),
  P("따라서 판단은 다음과 같이 정리된다.", { after: 100 }),
  ...bullets([
    [["15.1조를 정당화하려면",{bold:true,color:DEEP}],[" 정상화 영업이익 1.1조원(2024년 최호황 수준의 항구화) + 배수 12~13배가 동시에 성립해야 한다. 현재의 규제·경쟁 지형에서 이는 낙관적 가정이다."]],
    [["10~12조원 구간",{bold:true,color:DEEP}],["은 장외시장, FI 장부가, 본 리포트의 SOTP가 모두 수렴하는 지대로, 현 시점 두나무의 본질가치로 보는 것이 타당하다."]],
    [["따라서 "],["두나무 밸류에이션의 다음 방향은 실적이 아니라 입법이 결정한다.",{bold:true,color:DEEP}],
     [" 디지털자산기본법의 대주주 지분 규제와 스테이블코인 '51% 룰'이 어떻게 확정되는지가, 15.1조가 프리미엄으로 남을지 정당한 가격이 될지를 가른다."]]
  ]),
  pbreak()
];

/* ---------------- 09 appendix ---------------- */
const srcRows = [
  ["2025년 연간 실적","두나무 공식 뉴스룸 (dunamu.com/news/1695), 블로터"],
  ["2026년 1분기 실적","두나무 분기보고서 (2026.5.15 공시), 뉴스핌"],
  ["2026년 상반기 실적","두나무 반기보고서 (2026.8.14 공시), ZDNet Korea, 이투데이"],
  ["자본총계·예수부채·부채비율","블로터 (2025년 결산 기준 분석)"],
  ["보유 가상자산·BTC 수량","블로터 「코인 포트폴리오」, 전자신문, 업비트 실사보고서"],
  ["시장점유율·거래대금","코인게코, 이투데이, 비즈워치, 디지털타임스"],
  ["주식교환 비율·기업가치","인베스트조선, 머니투데이, 디일렉, 경향신문 (2025.11.26)"],
  ["주식교환 일정 연기","파이낸셜뉴스, 아시아투데이 (2026.7)"],
  ["지분구조·블록딜","이투데이, 딜사이트, 이데일리, 뉴스저널리즘 (2026.5)"],
  ["장외 시세","증권플러스 비상장, 서울거래 비상장 (2026.4)"],
  ["배당 정책","뉴스1, 전자신문 (2026.4)"],
  ["대주주 지분 규제","디지털타임스, 한국경제, 알파경제 (2026.6~7)"],
  ["FIU 소송","서울신문, 파이낸셜뉴스, 이투데이 (2026.4.9)"],
  ["코인베이스 비교지표","companiesmarketcap, stockanalysis.com (2026.8)"],
  ["BTC 시세·환율","2026.8.19 기준 약 $68,266 / 원달러 약 1,410원"]
];

const s9 = [
  H1("09", "부록 — 데이터 출처"),
  P("본 리포트의 모든 수치는 아래 공개 자료에 기반한다. 추정치·가정은 본문에 명시적으로 구분 표기했다.", { size: 17, color: GREY, after: 160 }),
  tbl([3000,6638], [
    { cells: [{t:"항목"},{t:"출처"}], kind:"head" },
    ...srcRows.map(r => ({ cells: [{t:r[0],align:AlignmentType.LEFT,size:16},{t:r[1],align:AlignmentType.LEFT,size:16}] }))
  ]),
  spacer(280),
  callout("고지사항 (Disclaimer)", [
    ["본 문서는 공개된 언론 보도 및 공시 자료를 바탕으로 작성된 "],["분석 자료",{bold:true,color:DEEP}],
    ["로, 특정 증권의 매매를 권유하거나 투자 자문을 제공하지 않는다. 두나무는 비상장회사로서 재무제표 세부 항목이 완전히 공개되지 않으며, "],
    ["자체 순현금 규모, 2026년 연간 추정치, 정상화 이익 수준은 본 리포트의 가정",{bold:true,color:DEEP}],
    ["이다. 가상자산 시장의 특성상 실제 결과는 본 분석과 크게 다를 수 있으며, 투자 판단과 그 결과에 대한 책임은 이용자 본인에게 있다."]
  ], true)
];

/* ---------------- document ---------------- */
const doc = new Document({
  creator: "Choy",
  title: "두나무(Dunamu) 기업가치 평가 리포트",
  description: "업비트 운영사 두나무의 SOTP 기반 기업가치 평가 (2026년 8월)",
  styles: { default: { document: { run: { font: FONT, size: 18, color: "1E293B" } } } },
  numbering: { config: [{ reference: "bul", levels: [{
      level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 340, hanging: 200 } },
               run: { font: FONT, color: SKY, bold: true } } }] }] },
  sections: [{
    properties: {
      page: { size: { width: 11906, height: 16838 },
              margin: { top: 1134, right: 1134, bottom: 1134, left: 1134 } },
      titlePage: true
    },
    footers: {
      default: new Footer({ children: [ new Paragraph({ alignment: AlignmentType.CENTER,
        children: [ run("두나무 기업가치 평가 리포트 · 2026년 8월 · ", { size: 15, color: "94A3B8" }),
                    new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 15, color: "94A3B8" }),
                    run(" / ", { size: 15, color: "94A3B8" }),
                    new TextRun({ children: [PageNumber.TOTAL_PAGES], font: FONT, size: 15, color: "94A3B8" }) ] }) ] }),
      first: new Footer({ children: [ new Paragraph({ children: [] }) ] })
    },
    children: [...cover, ...s1, ...s2, ...s3, ...s4, ...s5, ...s6, ...s7, ...s8, ...s9]
  }]
});

Packer.toBuffer(doc).then(b => {
  fs.writeFileSync(process.argv[2], b);
  console.log("written", process.argv[2], b.length, "bytes");
});
