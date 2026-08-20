/**
 * 디지털자산 기초 교육자료 생성 스크립트
 * 실행: node build_deck.js
 */
const pptxgen = require("pptxgenjs");

const NAVY = "16234B";      // 주조색 (60-70%)
const NAVY_DEEP = "0C1530"; // 더 짙은 배경
const ICE = "CFDDF5";       // 보조색
const GOLD = "E9A227";      // 강조색
const SLATE = "5A6580";     // 본문 보조 텍스트
const WHITE = "FFFFFF";
const PAPER = "F4F6FB";     // 밝은 슬라이드 배경
const CARD = "FFFFFF";

const HEAD = "맑은 고딕";
const BODY = "맑은 고딕";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.author = "디지털자산 교육 TF";
pres.title = "디지털자산 기초 교육";

const W = 13.33;
const M = 0.7; // 좌우 여백

/* ---------- 공통 헬퍼 ---------- */

// 밝은 본문 슬라이드의 제목 영역
function lightSlide(title, kicker) {
  const s = pres.addSlide();
  s.background = { color: PAPER };
  if (kicker) {
    s.addText(kicker, {
      x: M, y: 0.42, w: 8, h: 0.3,
      fontFace: BODY, fontSize: 12, bold: true, color: GOLD,
      charSpacing: 2, margin: 0,
    });
  }
  s.addText(title, {
    x: M, y: kicker ? 0.72 : 0.6, w: 11.9, h: 0.75,
    fontFace: HEAD, fontSize: 32, bold: true, color: NAVY, margin: 0,
  });
  return s;
}

// 모티프: 금색 원 안의 숫자/기호
function goldCircle(s, x, y, d, label, opts = {}) {
  s.addShape(pres.ShapeType.ellipse, {
    x, y, w: d, h: d,
    fill: { color: opts.fill || GOLD },
    line: { color: opts.fill || GOLD, width: 0 },
  });
  s.addText(label, {
    x, y, w: d, h: d,
    fontFace: HEAD, fontSize: opts.size || 16, bold: true,
    color: opts.color || NAVY, align: "center", valign: "middle", margin: 0,
  });
}

// 흰 카드 (그림자 O, 스트라이프 X)
function card(s, x, y, w, h, fill) {
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.09,
    fill: { color: fill || CARD },
    line: { color: "E1E7F2", width: 1 },
    shadow: { type: "outer", color: "8899BB", blur: 10, offset: 2, angle: 90, opacity: 0.25 },
  });
}

// 파트 구분 슬라이드
function divider(num, title, desc) {
  const s = pres.addSlide();
  s.background = { color: NAVY };
  goldCircle(s, M, 2.55, 1.5, num, { size: 44 });
  s.addText(title, {
    x: M + 2.0, y: 2.55, w: 9.3, h: 0.85,
    fontFace: HEAD, fontSize: 38, bold: true, color: WHITE, margin: 0, valign: "middle",
  });
  s.addText(desc, {
    x: M + 2.0, y: 3.45, w: 9.3, h: 0.7,
    fontFace: BODY, fontSize: 15, color: ICE, margin: 0,
  });
  return s;
}

function notes(s, t) { s.addNotes(t); }

/* ---------- 1. 표지 ---------- */
{
  const s = pres.addSlide();
  s.background = { color: NAVY_DEEP };

  // 배경 모티프: 큰 반투명 원 3개
  s.addShape(pres.ShapeType.ellipse, {
    x: 9.6, y: -1.5, w: 5.4, h: 5.4,
    fill: { color: "24356E", transparency: 35 }, line: { width: 0 },
  });
  s.addShape(pres.ShapeType.ellipse, {
    x: 11.2, y: 4.2, w: 3.4, h: 3.4,
    fill: { color: "1B2A57" }, line: { width: 0 },
  });
  s.addShape(pres.ShapeType.ellipse, {
    x: 11.85, y: 5.3, w: 0.62, h: 0.62,
    fill: { color: GOLD }, line: { width: 0 },
  });
  s.addShape(pres.ShapeType.ellipse, {
    x: 8.4, y: 2.5, w: 2.2, h: 2.2,
    fill: { color: "1D2C5E", transparency: 20 }, line: { width: 0 },
  });

  s.addText("DIGITAL ASSET · BASIC COURSE", {
    x: M, y: 1.75, w: 8, h: 0.3,
    fontFace: BODY, fontSize: 12, bold: true, color: GOLD, charSpacing: 3, margin: 0,
  });
  s.addText("디지털자산 기초 교육", {
    x: M, y: 2.2, w: 8.6, h: 1.15,
    fontFace: HEAD, fontSize: 50, bold: true, color: WHITE, margin: 0,
  });
  s.addText("블록체인의 원리부터 자산 유형·보관·규제·리스크까지,\n처음 접하는 사람을 위한 한 시간짜리 입문 과정", {
    x: M, y: 3.5, w: 8.0, h: 1.0,
    fontFace: BODY, fontSize: 16, color: ICE, lineSpacing: 26, margin: 0,
  });

  s.addShape(pres.ShapeType.line, {
    x: M, y: 4.85, w: 2.0, h: 0,
    line: { color: GOLD, width: 3 },
  });
  s.addText("교육 대상: 디지털자산 비전문 임직원 · 신입 구성원\n소요 시간: 약 60분 (Q&A 포함)", {
    x: M, y: 5.05, w: 7.5, h: 0.8,
    fontFace: BODY, fontSize: 13, color: "9FB0D6", lineSpacing: 22, margin: 0,
  });
  notes(s, "환영 인사와 함께 과정 목적을 소개합니다. 이 교육은 투자 권유가 아니라 개념 이해와 리스크 인식을 목표로 한다는 점을 먼저 짚어 주세요.");
}

/* ---------- 2. 학습 목표 / 목차 ---------- */
{
  const s = lightSlide("이 과정에서 다루는 내용", "AGENDA");
  const items = [
    ["01", "디지털자산의 정의", "무엇을 자산이라 부르는가"],
    ["02", "블록체인 작동 원리", "거래가 확정되는 6단계"],
    ["03", "자산의 6가지 유형", "코인·스테이블코인·토큰증권 등"],
    ["04", "지갑과 키 관리", "소유를 증명하는 방법"],
    ["05", "거래 방식의 이해", "중앙화 거래소와 DEX"],
    ["06", "국내 규제와 제도", "특금법에서 이용자보호법까지"],
    ["07", "주요 리스크", "변동성·보안·규제·사기"],
    ["08", "안전 수칙 체크리스트", "시작 전 확인할 7가지"],
  ];
  const cw = 5.75, ch = 0.98, gapX = 0.38, gapY = 0.36;
  items.forEach((it, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = M + col * (cw + gapX);
    const y = 1.92 + row * (ch + gapY);
    card(s, x, y, cw, ch);
    goldCircle(s, x + 0.28, y + 0.24, 0.5, it[0], { size: 13 });
    s.addText(it[1], {
      x: x + 0.95, y: y + 0.18, w: cw - 1.15, h: 0.34,
      fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0, valign: "middle",
    });
    s.addText(it[2], {
      x: x + 0.95, y: y + 0.53, w: cw - 1.15, h: 0.3,
      fontFace: BODY, fontSize: 11.5, color: SLATE, margin: 0, valign: "middle",
    });
  });
  notes(s, "8개 모듈을 3개 파트로 묶어 진행합니다. 참석자에게 궁금한 항목을 미리 물어보고 해당 파트에서 더 시간을 배분하세요.");
}

/* ---------- 3. PART 1 ---------- */
divider("1", "기초 개념 이해하기", "디지털자산이 무엇이고, 어떤 기술 위에서 움직이는가");

/* ---------- 4. 디지털자산이란? ---------- */
{
  const s = lightSlide("디지털자산이란 무엇인가", "정의");
  s.addText("전자적 형태로 존재하며 소유권과 이전 기록이 분산원장에 남는 재산적 가치", {
    x: M, y: 1.5, w: 11.9, h: 0.4,
    fontFace: BODY, fontSize: 15, italic: true, color: SLATE, margin: 0,
  });

  const feats = [
    ["디", "디지털 형태", "실물 없이 데이터로만 존재하며 네트워크를 통해 이전됩니다."],
    ["분", "분산 기록", "중앙 서버가 아닌 다수의 참여자가 같은 장부를 나눠 보관합니다."],
    ["희", "희소성 설계", "발행량과 규칙이 코드로 정해져 임의 증발행이 어렵습니다."],
    ["이", "이전 가능성", "국경·영업시간과 무관하게 P2P로 소유권을 넘길 수 있습니다."],
  ];
  const cw = 2.85, gap = 0.32;
  feats.forEach((f, i) => {
    const x = M + i * (cw + gap);
    card(s, x, 2.15, cw, 2.3);
    goldCircle(s, x + 0.3, 2.45, 0.62, f[0], { size: 17 });
    s.addText(f[1], {
      x: x + 0.3, y: 3.2, w: cw - 0.6, h: 0.32,
      fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0,
    });
    s.addText(f[2], {
      x: x + 0.3, y: 3.55, w: cw - 0.6, h: 0.82,
      fontFace: BODY, fontSize: 11.5, color: SLATE, lineSpacing: 17, margin: 0,
    });
  });

  // 하단 유의 박스
  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 4.72, w: 11.93, h: 1.55, rectRadius: 0.09,
    fill: { color: NAVY }, line: { width: 0 },
  });
  s.addText("법적으로는 이렇게 부릅니다", {
    x: M + 0.45, y: 4.95, w: 5, h: 0.3,
    fontFace: HEAD, fontSize: 13, bold: true, color: GOLD, margin: 0,
  });
  s.addText([
    { text: "가상자산", options: { bold: true, color: WHITE } },
    { text: "  국내 법령(특정금융정보법·가상자산이용자보호법)에서 쓰는 공식 용어입니다.", options: { color: ICE } },
    { text: "\n" },
    { text: "암호화폐 / 코인", options: { bold: true, color: WHITE } },
    { text: "  일상에서 널리 쓰이지만 법률 용어는 아닙니다. 화폐로 오해되기 쉬워 주의가 필요합니다.", options: { color: ICE } },
  ], {
    x: M + 0.45, y: 5.3, w: 11.0, h: 0.85,
    fontFace: BODY, fontSize: 12.5, lineSpacing: 21, margin: 0,
  });
  notes(s, "'가상자산'이 법령상 용어이고 '암호화폐'는 통칭이라는 점을 강조하세요. 게임 아이템, 마일리지처럼 이전이 제한된 것은 법적 가상자산에서 제외되는 경우가 있습니다.");
}

/* ---------- 5. 블록체인 작동 원리 ---------- */
{
  const s = lightSlide("블록체인은 어떻게 거래를 확정하는가", "작동 원리");

  const steps = [
    ["1", "거래 생성", "보내는 사람이 개인키로 서명한 거래를 만듭니다."],
    ["2", "네트워크 전파", "거래가 전 세계 노드에 동시에 전달됩니다."],
    ["3", "검증", "잔액과 서명이 규칙에 맞는지 노드들이 확인합니다."],
    ["4", "블록 생성", "검증된 거래들이 하나의 블록으로 묶입니다."],
    ["5", "합의", "작업증명·지분증명 등으로 블록이 승인됩니다."],
    ["6", "연결·확정", "이전 블록에 사슬처럼 이어져 되돌리기 어려워집니다."],
  ];
  const cw = 1.86, gap = 0.16;
  steps.forEach((st, i) => {
    const x = M + i * (cw + gap);
    card(s, x, 1.75, cw, 2.4);
    goldCircle(s, x + (cw - 0.55) / 2, 2.0, 0.55, st[0], { size: 15 });
    s.addText(st[1], {
      x: x + 0.12, y: 2.68, w: cw - 0.24, h: 0.32,
      fontFace: HEAD, fontSize: 13, bold: true, color: NAVY, align: "center", margin: 0,
    });
    s.addText(st[2], {
      x: x + 0.14, y: 3.0, w: cw - 0.28, h: 1.0,
      fontFace: BODY, fontSize: 10.5, color: SLATE, align: "center", lineSpacing: 15, margin: 0,
    });
    if (i < steps.length - 1) {
      s.addText("›", {
        x: x + cw, y: 2.05, w: gap, h: 0.45,
        fontFace: BODY, fontSize: 20, bold: true, color: GOLD, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  s.addText("그래서 무엇이 달라지는가", {
    x: M, y: 4.5, w: 6, h: 0.35,
    fontFace: HEAD, fontSize: 17, bold: true, color: NAVY, margin: 0,
  });
  const outs = [
    ["위·변조가 어렵다", "블록을 고치려면 이후 모든 블록을 다시 계산해야 합니다."],
    ["누구나 검증한다", "공개 블록체인의 기록은 누구든 직접 조회할 수 있습니다."],
    ["중개자가 줄어든다", "은행·청산기관 없이 당사자 간 이전이 가능합니다."],
  ];
  const ow = 3.87, ogap = 0.16;
  outs.forEach((o, i) => {
    const x = M + i * (ow + ogap);
    card(s, x, 4.95, ow, 1.35);
    s.addText(o[0], {
      x: x + 0.28, y: 5.12, w: ow - 0.5, h: 0.3,
      fontFace: HEAD, fontSize: 13.5, bold: true, color: NAVY, margin: 0,
    });
    s.addText(o[1], {
      x: x + 0.28, y: 5.45, w: ow - 0.5, h: 0.72,
      fontFace: BODY, fontSize: 11, color: SLATE, lineSpacing: 16, margin: 0,
    });
  });
  notes(s, "'되돌릴 수 없다'는 성질은 장점이자 최대 리스크입니다. 잘못 보낸 코인은 취소가 사실상 불가능하다는 점을 여기서 처음 언급하고, 리스크 파트에서 다시 다룹니다.");
}

/* ---------- 6. 자산의 6가지 유형 ---------- */
{
  const s = lightSlide("디지털자산의 6가지 유형", "분류");
  const types = [
    ["₿", "비트코인", "최초의 디지털자산. 발행량이 2,100만 개로 정해져 있어 가치 저장 수단으로 논의됩니다."],
    ["◈", "알트코인", "이더리움 등 비트코인 외의 코인. 스마트컨트랙트 등 자체 기능을 목표로 합니다."],
    ["＄", "스테이블코인", "달러 등 법정통화에 가치를 연동. 준비자산의 실재 여부가 핵심 점검 사항입니다."],
    ["◎", "유틸리티 토큰", "특정 서비스 내 이용권·수수료 지불 수단. 프로젝트 존속 여부에 가치가 좌우됩니다."],
    ["▤", "토큰증권(STO)", "부동산·채권 등 실물 자산의 권리를 토큰화. 자본시장법의 증권 규제를 받습니다."],
    ["◇", "NFT", "대체 불가능한 고유 토큰. 예술품·티켓·증명서 등에 쓰이며 유동성이 낮은 편입니다."],
  ];
  const cw = 3.87, chh = 2.05, gx = 0.16, gy = 0.22;
  types.forEach((t, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = M + col * (cw + gx);
    const y = 1.75 + row * (chh + gy);
    card(s, x, y, cw, chh);
    goldCircle(s, x + 0.3, y + 0.28, 0.62, t[0], { size: 19 });
    s.addText(t[1], {
      x: x + 1.05, y: y + 0.32, w: cw - 1.3, h: 0.42,
      fontFace: HEAD, fontSize: 15.5, bold: true, color: NAVY, valign: "middle", margin: 0,
    });
    s.addText(t[2], {
      x: x + 0.3, y: y + 1.02, w: cw - 0.6, h: 0.85,
      fontFace: BODY, fontSize: 11, color: SLATE, lineSpacing: 16, margin: 0,
    });
  });
  s.addText("※ 같은 이름의 토큰이라도 실제 권리 내용과 적용 법률은 다를 수 있습니다. 명칭이 아니라 '무슨 권리를 주는가'로 판단하세요.", {
    x: M, y: 6.32, w: 11.93, h: 0.35,
    fontFace: BODY, fontSize: 11, italic: true, color: SLATE, margin: 0,
  });
  notes(s, "스테이블코인은 '안정'이라는 이름과 달리 준비자산 부실 시 연동이 깨질 수 있습니다. 과거 알고리즘형 스테이블코인 붕괴 사례를 예시로 들면 이해가 빠릅니다.");
}

/* ---------- 7. 법정화폐와의 비교 ---------- */
{
  const s = lightSlide("법정화폐와 무엇이 다른가", "비교");

  const colW = 5.29, gap = 1.35;
  const rows = [
    ["발행 주체", "중앙은행", "네트워크 프로토콜 / 발행 재단"],
    ["공급량 결정", "통화정책에 따라 조절", "코드에 규칙으로 고정 또는 사전 공개"],
    ["가치 안정성", "상대적으로 안정", "변동성이 매우 큼"],
    ["거래 시간", "영업일·영업시간 중심", "연중무휴 24시간"],
    ["예금자 보호", "예금자보호법 적용", "원칙적으로 미적용"],
    ["거래 취소", "일정 조건에서 가능", "확정 후 되돌리기 사실상 불가"],
  ];

  // 헤더
  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 1.62, w: colW, h: 0.55, rectRadius: 0.07,
    fill: { color: SLATE }, line: { width: 0 },
  });
  s.addText("법정화폐 (원화·달러)", {
    x: M, y: 1.62, w: colW, h: 0.55,
    fontFace: HEAD, fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0,
  });
  s.addShape(pres.ShapeType.roundRect, {
    x: M + colW + gap, y: 1.62, w: colW, h: 0.55, rectRadius: 0.07,
    fill: { color: NAVY }, line: { width: 0 },
  });
  s.addText("디지털자산", {
    x: M + colW + gap, y: 1.62, w: colW, h: 0.55,
    fontFace: HEAD, fontSize: 15, bold: true, color: GOLD, align: "center", valign: "middle", margin: 0,
  });

  rows.forEach((r, i) => {
    const y = 2.32 + i * 0.72;
    card(s, M, y, colW, 0.6);
    card(s, M + colW + gap, y, colW, 0.6);
    // 항목 라벨 (가운데 위치)
    s.addText(r[0], {
      x: M + colW, y, w: gap, h: 0.6,
      fontFace: BODY, fontSize: 11, bold: true, color: SLATE, align: "center", valign: "middle", margin: 0,
    });
    s.addText(r[1], {
      x: M + 0.3, y, w: colW - 0.6, h: 0.6,
      fontFace: BODY, fontSize: 12.5, color: NAVY, valign: "middle", margin: 0,
    });
    s.addText(r[2], {
      x: M + colW + gap + 0.3, y, w: colW - 0.6, h: 0.6,
      fontFace: BODY, fontSize: 12.5, color: NAVY, valign: "middle", margin: 0,
    });
  });
  notes(s, "핵심은 예금자 보호 미적용과 거래 취소 불가입니다. 은행 서비스와 같은 안전망을 기대하면 안 된다는 점을 분명히 전달하세요.");
}

/* ---------- 8. PART 2 ---------- */
divider("2", "보유하고 거래하기", "지갑·개인키·거래소 — 실제로 자산을 다루는 방법");

/* ---------- 9. 지갑과 키 관리 ---------- */
{
  const s = lightSlide("지갑과 키: 소유를 증명하는 방법", "보관");

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 1.55, w: 11.93, h: 1.1, rectRadius: 0.09,
    fill: { color: NAVY }, line: { width: 0 },
  });
  s.addText("지갑은 코인을 담는 통이 아니라, 블록체인 위의 내 자산을 움직일 수 있는 '열쇠'를 보관하는 도구입니다.", {
    x: M + 0.45, y: 1.55, w: 11.0, h: 1.1,
    fontFace: HEAD, fontSize: 16, bold: true, color: WHITE, valign: "middle", margin: 0,
  });

  const keys = [
    ["공개키 / 지갑주소", "계좌번호에 해당합니다. 남에게 알려 주어야 입금을 받을 수 있습니다.", ICE],
    ["개인키 / 시드문구", "비밀번호이자 인감입니다. 유출되면 자산을 즉시 잃고, 분실하면 복구가 불가능합니다.", GOLD],
  ];
  keys.forEach((k, i) => {
    const x = M + i * (5.91 + 0.11);
    card(s, x, 2.9, 5.91, 1.25);
    s.addShape(pres.ShapeType.ellipse, {
      x: x + 0.28, y: 3.18, w: 0.16, h: 0.16,
      fill: { color: k[2] === ICE ? SLATE : GOLD }, line: { width: 0 },
    });
    s.addText(k[0], {
      x: x + 0.58, y: 3.06, w: 5.1, h: 0.35,
      fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0, valign: "middle",
    });
    s.addText(k[1], {
      x: x + 0.58, y: 3.42, w: 5.1, h: 0.6,
      fontFace: BODY, fontSize: 11.5, color: SLATE, lineSpacing: 16, margin: 0,
    });
  });

  s.addText("보관 방식 선택하기", {
    x: M, y: 4.42, w: 6, h: 0.35,
    fontFace: HEAD, fontSize: 17, bold: true, color: NAVY, margin: 0,
  });
  const wallets = [
    ["핫월렛", "인터넷에 연결된 지갑", "거래가 편리하지만 해킹·피싱에 노출됩니다. 소액 거래용."],
    ["콜드월렛", "오프라인 하드웨어 지갑", "온라인 공격에서 안전하나 기기 분실·고장에 대비해야 합니다."],
    ["거래소 보관", "거래소가 대신 보관", "편리하지만 개인키는 거래소가 쥡니다. 거래소 사고 시 영향을 받습니다."],
  ];
  const ww = 3.87, wg = 0.16;
  wallets.forEach((w, i) => {
    const x = M + i * (ww + wg);
    card(s, x, 4.85, ww, 1.55);
    s.addText(w[0], {
      x: x + 0.28, y: 5.0, w: ww - 0.5, h: 0.32,
      fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0,
    });
    s.addText(w[1], {
      x: x + 0.28, y: 5.32, w: ww - 0.5, h: 0.28,
      fontFace: BODY, fontSize: 11, bold: true, color: GOLD, margin: 0,
    });
    s.addText(w[2], {
      x: x + 0.28, y: 5.63, w: ww - 0.5, h: 0.68,
      fontFace: BODY, fontSize: 11, color: SLATE, lineSpacing: 16, margin: 0,
    });
  });
  notes(s, "'Not your keys, not your coins'라는 표현을 소개하세요. 시드문구를 사진으로 찍거나 클라우드·메신저에 보관하지 말 것을 반드시 강조합니다.");
}

/* ---------- 10. 거래 방식 ---------- */
{
  const s = lightSlide("어디에서 거래하는가", "거래 방식");

  const cols = [
    {
      title: "중앙화 거래소 (CEX)",
      sub: "회사가 운영하는 거래 플랫폼",
      color: NAVY,
      pros: ["원화 입출금 지원", "사용이 쉽고 유동성이 큼", "고객센터 등 지원 창구 존재"],
      cons: ["자산을 거래소가 보관", "거래소 파산·해킹 위험", "실명계좌·신고 요건 확인 필요"],
    },
    {
      title: "탈중앙 거래소 (DEX)",
      sub: "스마트컨트랙트로 자동 체결",
      color: SLATE,
      pros: ["개인 지갑에서 직접 거래", "상장 제한이 적음", "운영 주체 리스크가 낮음"],
      cons: ["오조작 시 되돌릴 수 없음", "코드 취약점·러그풀 위험", "원화 직접 입출금 불가"],
    },
  ];
  const cw = 5.75, gap = 0.43;
  cols.forEach((c, i) => {
    const x = M + i * (cw + gap);
    s.addShape(pres.ShapeType.roundRect, {
      x, y: 1.62, w: cw, h: 0.85, rectRadius: 0.07,
      fill: { color: c.color }, line: { width: 0 },
    });
    s.addText(c.title, {
      x: x + 0.3, y: 1.7, w: cw - 0.6, h: 0.35,
      fontFace: HEAD, fontSize: 16, bold: true, color: WHITE, margin: 0, valign: "middle",
    });
    s.addText(c.sub, {
      x: x + 0.3, y: 2.05, w: cw - 0.6, h: 0.3,
      fontFace: BODY, fontSize: 11.5, color: ICE, margin: 0, valign: "middle",
    });

    card(s, x, 2.62, cw, 1.75);
    s.addText("장점", {
      x: x + 0.3, y: 2.78, w: cw - 0.6, h: 0.3,
      fontFace: HEAD, fontSize: 13, bold: true, color: GOLD, margin: 0,
    });
    s.addText(c.pros.map((p, j) => ({
      text: p, options: { bullet: true, breakLine: j < c.pros.length - 1 },
    })), {
      x: x + 0.35, y: 3.1, w: cw - 0.7, h: 1.15,
      fontFace: BODY, fontSize: 12, color: NAVY, paraSpaceAfter: 6, margin: 0,
    });

    card(s, x, 4.52, cw, 1.75);
    s.addText("유의점", {
      x: x + 0.3, y: 4.68, w: cw - 0.6, h: 0.3,
      fontFace: HEAD, fontSize: 13, bold: true, color: "B3452F", margin: 0,
    });
    s.addText(c.cons.map((p, j) => ({
      text: p, options: { bullet: true, breakLine: j < c.cons.length - 1 },
    })), {
      x: x + 0.35, y: 5.0, w: cw - 0.7, h: 1.15,
      fontFace: BODY, fontSize: 12, color: NAVY, paraSpaceAfter: 6, margin: 0,
    });
  });
  s.addText("국내에서는 금융정보분석원(FIU)에 신고를 마친 사업자인지 먼저 확인하는 것이 기본입니다.", {
    x: M, y: 6.42, w: 11.93, h: 0.35,
    fontFace: BODY, fontSize: 11.5, italic: true, color: SLATE, margin: 0,
  });
  notes(s, "미신고 해외 거래소 이용 시 출금 제한·법적 분쟁에서 보호받기 어렵다는 점을 설명하세요.");
}

/* ---------- 11. 투자 원칙 + 차트 ---------- */
{
  const s = lightSlide("투자 전에 세워야 할 원칙", "리스크 관리");

  s.addText([
    { text: "아래 배분은 특정 상품 추천이 아니라 ", options: { color: SLATE } },
    { text: "'감당 가능한 금액만'", options: { color: NAVY, bold: true } },
    { text: " 이라는 원칙을 보여주기 위한 예시입니다.", options: { color: SLATE } },
  ], {
    x: M, y: 1.5, w: 11.9, h: 0.35,
    fontFace: BODY, fontSize: 13, italic: true, margin: 0,
  });

  s.addChart(pres.ChartType.doughnut, [{
    name: "자산 배분 예시",
    labels: ["안정형 자산 (예금·채권 등)", "일반 투자자산", "고위험 자산 (디지털자산 포함)"],
    values: [60, 30, 10],
  }], {
    x: M, y: 1.95, w: 5.6, h: 4.35,
    chartColors: [NAVY, SLATE, GOLD],
    holeSize: 55,
    showTitle: true,
    title: "고위험 자산 비중 예시",
    titleColor: NAVY, titleFontFace: HEAD, titleFontSize: 14,
    showValue: true,
    dataLabelPosition: "ctr",
    dataLabelColor: WHITE, dataLabelFontFace: BODY, dataLabelFontSize: 12, dataLabelFormatCode: '0"%"',
    showLegend: true, legendPos: "b",
    legendColor: NAVY, legendFontFace: BODY, legendFontSize: 11,
  });

  const rules = [
    ["잃어도 생활이 흔들리지 않는 금액만", "빚을 내거나 생활비·전세금으로 투자하지 않습니다."],
    ["한 종목에 몰지 않기", "특정 코인·특정 거래소에 자산을 집중하지 않습니다."],
    ["백서와 발행 주체를 직접 확인", "수익률 광고가 아니라 무엇을 하는 프로젝트인지 봅니다."],
    ["원금 보장·확정 수익은 신호등", "디지털자산에서 원금 보장 약속은 사실상 사기 신호입니다."],
  ];
  const rx = M + 6.05, rw = 6.58;
  rules.forEach((r, i) => {
    const y = 1.95 + i * 1.12;
    card(s, rx, y, rw, 0.98);
    goldCircle(s, rx + 0.28, y + 0.25, 0.48, String(i + 1), { size: 13 });
    s.addText(r[0], {
      x: rx + 0.92, y: y + 0.14, w: rw - 1.15, h: 0.34,
      fontFace: HEAD, fontSize: 14, bold: true, color: NAVY, margin: 0, valign: "middle",
    });
    s.addText(r[1], {
      x: rx + 0.92, y: y + 0.5, w: rw - 1.15, h: 0.34,
      fontFace: BODY, fontSize: 11.5, color: SLATE, margin: 0, valign: "middle",
    });
  });
  notes(s, "본 교육은 투자 자문이 아니며 어떤 종목도 추천하지 않는다는 점을 다시 한 번 명확히 하세요.");
}

/* ---------- 12. PART 3 ---------- */
divider("3", "제도와 안전 수칙", "국내 규제 체계, 대표적인 리스크와 사기 수법에 대비하기");

/* ---------- 13. 국내 규제 프레임워크 ---------- */
{
  const s = lightSlide("국내 제도는 이렇게 정비되어 왔다", "규제");

  const tl = [
    ["2017", "정부 합동 대책", "가상통화 관련 대책 발표, 금융기관 취급 제한 등 초기 대응이 시작되었습니다."],
    ["2021", "특정금융정보법 시행", "가상자산사업자 신고제와 자금세탁방지(AML)·실명확인 계좌 의무가 도입되었습니다."],
    ["2023", "토큰증권(STO) 정비", "증권 성격의 토큰은 자본시장법에 따라 규율한다는 방향이 제시되었습니다."],
    ["2024", "가상자산이용자보호법 시행", "예치금 보호, 자산 분리보관, 불공정거래 처벌 등 이용자 보호 장치가 마련되었습니다."],
    ["이후", "2단계 입법 논의", "발행·공시, 스테이블코인 등 남은 영역에 대한 규율 논의가 이어지고 있습니다."],
  ];

  const bw = 2.32, bg = 0.13;
  // 연결선
  s.addShape(pres.ShapeType.line, {
    x: M + 0.6, y: 2.28, w: 11.93 - 1.2, h: 0,
    line: { color: "C7D2E8", width: 2 },
  });
  tl.forEach((t, i) => {
    const x = M + i * (bw + bg);
    goldCircle(s, x + (bw - 0.42) / 2, 2.07, 0.42, "", { size: 10 });
    s.addText(t[0], {
      x, y: 1.62, w: bw, h: 0.35,
      fontFace: HEAD, fontSize: 17, bold: true, color: NAVY, align: "center", margin: 0,
    });
    card(s, x, 2.72, bw, 2.5);
    s.addText(t[1], {
      x: x + 0.18, y: 2.9, w: bw - 0.36, h: 0.72,
      fontFace: HEAD, fontSize: 12.5, bold: true, color: NAVY, align: "center", lineSpacing: 17, margin: 0,
    });
    s.addText(t[2], {
      x: x + 0.18, y: 3.66, w: bw - 0.36, h: 1.42,
      fontFace: BODY, fontSize: 10.5, color: SLATE, align: "center", lineSpacing: 15, margin: 0,
    });
  });

  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 5.5, w: 11.93, h: 1.05, rectRadius: 0.09,
    fill: { color: NAVY }, line: { width: 0 },
  });
  s.addText([
    { text: "실무 포인트  ", options: { bold: true, color: GOLD } },
    { text: "신고된 사업자인지 확인 · 시세조종과 미공개정보 이용은 형사처벌 대상 · 제도는 계속 바뀌므로 최신 공지를 확인", options: { color: WHITE } },
  ], {
    x: M + 0.45, y: 5.5, w: 11.0, h: 1.05,
    fontFace: BODY, fontSize: 13, valign: "middle", lineSpacing: 20, margin: 0,
  });
  s.addText("※ 시행 시기와 세부 내용은 법령 개정에 따라 달라질 수 있으므로, 실제 업무 적용 시 최신 법령과 감독기관 공지를 확인하시기 바랍니다.", {
    x: M, y: 6.62, w: 11.93, h: 0.3,
    fontFace: BODY, fontSize: 10, italic: true, color: SLATE, margin: 0,
  });
  notes(s, "규제는 빠르게 바뀌는 영역입니다. 교육 시점 기준으로 최신 내용을 반드시 확인하고 업데이트해서 진행하세요.");
}

/* ---------- 14. 주요 리스크 ---------- */
{
  const s = lightSlide("반드시 알아야 할 4대 리스크", "리스크");
  const risks = [
    ["가", "가격 변동성", "하루에도 두 자릿수 등락이 나타날 수 있습니다. 단기 자금으로 접근하면 손실이 확정되기 쉽습니다."],
    ["보", "보안 사고", "거래소 해킹, 피싱 사이트, 악성 앱으로 개인키가 유출되면 자산 회수가 사실상 불가능합니다."],
    ["규", "규제 변화", "국가별 정책 변화로 거래·출금·세제가 달라질 수 있고, 프로젝트가 상장폐지될 수 있습니다."],
    ["유", "유동성 부족", "거래량이 적은 종목은 원하는 가격에 팔지 못하거나 아예 매도가 어려울 수 있습니다."],
  ];
  const cw = 5.75, chh = 1.92, gx = 0.43, gy = 0.26;
  risks.forEach((r, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = M + col * (cw + gx);
    const y = 1.78 + row * (chh + gy);
    card(s, x, y, cw, chh);
    goldCircle(s, x + 0.32, y + 0.32, 0.7, r[0], { size: 20 });
    s.addText(r[1], {
      x: x + 1.2, y: y + 0.35, w: cw - 1.5, h: 0.42,
      fontFace: HEAD, fontSize: 17, bold: true, color: NAVY, valign: "middle", margin: 0,
    });
    s.addText(r[2], {
      x: x + 1.2, y: y + 0.85, w: cw - 1.5, h: 0.95,
      fontFace: BODY, fontSize: 12, color: SLATE, lineSpacing: 18, margin: 0,
    });
  });
  s.addShape(pres.ShapeType.roundRect, {
    x: M, y: 6.15, w: 11.93, h: 0.75, rectRadius: 0.09,
    fill: { color: NAVY }, line: { width: 0 },
  });
  s.addText("네 가지 리스크는 동시에 찾아옵니다 — 가격이 급락할 때 출금이 몰리고, 그 틈을 노린 사기가 늘어납니다.", {
    x: M + 0.45, y: 6.15, w: 11.0, h: 0.75,
    fontFace: HEAD, fontSize: 13.5, bold: true, color: WHITE, valign: "middle", margin: 0,
  });
  notes(s, "실제 사고는 단독으로 오지 않는다는 점을 강조하세요. 시장 급락기에 사기 신고가 함께 증가하는 패턴을 설명하면 좋습니다.");
}

/* ---------- 15. 사기 수법과 예방 ---------- */
{
  const s = lightSlide("대표적인 사기 수법과 예방 수칙", "안전");

  s.addText("이런 제안은 의심하세요", {
    x: M, y: 1.5, w: 5.75, h: 0.35,
    fontFace: HEAD, fontSize: 17, bold: true, color: "B3452F", margin: 0,
  });
  const scams = [
    ["원금 보장 · 확정 수익 약속", "月 O% 확정 지급을 내세우는 예치·채굴 상품은 폰지 구조일 가능성이 큽니다."],
    ["리딩방 · 단톡방 추천", "함께 사서 올리자는 제안은 시세조종이며 참여자도 처벌 대상이 될 수 있습니다."],
    ["가짜 거래소 · 피싱 링크", "문자·SNS 링크로 접속한 사이트에 지갑을 연결하면 자산이 즉시 빠져나갑니다."],
    ["로맨스 스캠 · 지인 사칭", "친분을 쌓은 뒤 투자를 권유하고 출금 시 수수료를 계속 요구합니다."],
  ];
  scams.forEach((sc, i) => {
    const y = 1.95 + i * 1.15;
    card(s, M, y, 5.75, 1.0);
    s.addShape(pres.ShapeType.ellipse, {
      x: M + 0.28, y: y + 0.29, w: 0.42, h: 0.42,
      fill: { color: "B3452F" }, line: { width: 0 },
    });
    s.addText("!", {
      x: M + 0.28, y: y + 0.29, w: 0.42, h: 0.42,
      fontFace: HEAD, fontSize: 14, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0,
    });
    s.addText(sc[0], {
      x: M + 0.86, y: y + 0.14, w: 4.7, h: 0.34,
      fontFace: HEAD, fontSize: 13.5, bold: true, color: NAVY, valign: "middle", margin: 0,
    });
    s.addText(sc[1], {
      x: M + 0.86, y: y + 0.48, w: 4.7, h: 0.42,
      fontFace: BODY, fontSize: 11, color: SLATE, lineSpacing: 15, margin: 0,
    });
  });

  const rx = M + 6.18;
  s.addText("시작 전 7가지 체크리스트", {
    x: rx, y: 1.5, w: 6.45, h: 0.35,
    fontFace: HEAD, fontSize: 17, bold: true, color: NAVY, margin: 0,
  });
  s.addShape(pres.ShapeType.roundRect, {
    x: rx, y: 1.95, w: 6.45, h: 4.6, rectRadius: 0.09,
    fill: { color: NAVY }, line: { width: 0 },
  });
  const checks = [
    "신고된 국내 사업자인지 확인했다",
    "시드문구를 오프라인에 따로 보관했다",
    "2단계 인증(OTP)을 설정했다",
    "출금 주소를 소액으로 먼저 테스트했다",
    "백서와 발행 주체를 직접 읽어 봤다",
    "손실이 나도 감당 가능한 금액인가 확인했다",
    "수익 인증·추천 링크는 신뢰하지 않는다",
  ];
  checks.forEach((c, i) => {
    const y = 2.2 + i * 0.6;
    s.addShape(pres.ShapeType.roundRect, {
      x: rx + 0.35, y: y + 0.09, w: 0.3, h: 0.3, rectRadius: 0.05,
      fill: { color: GOLD }, line: { width: 0 },
    });
    s.addText("✓", {
      x: rx + 0.35, y: y + 0.09, w: 0.3, h: 0.3,
      fontFace: BODY, fontSize: 12, bold: true, color: NAVY, align: "center", valign: "middle", margin: 0,
    });
    s.addText(c, {
      x: rx + 0.82, y, w: 5.4, h: 0.48,
      fontFace: BODY, fontSize: 13, color: WHITE, valign: "middle", margin: 0,
    });
  });
  s.addText("피해가 의심되면 즉시 거래를 중단하고 경찰(112)·금융감독원(1332)에 신고하세요.", {
    x: M, y: 6.65, w: 11.93, h: 0.3,
    fontFace: BODY, fontSize: 11, italic: true, color: SLATE, margin: 0,
  });
  notes(s, "체크리스트는 인쇄해 배포하면 좋습니다. 특히 소액 테스트 송금 습관은 실수로 인한 자산 손실을 크게 줄여 줍니다.");
}

/* ---------- 16. 핵심 요약 ---------- */
{
  const s = lightSlide("오늘 기억할 5가지", "요약");
  const sums = [
    ["1", "디지털자산은 분산원장에 기록되는 재산적 가치이며, 국내 법령상 용어는 '가상자산'이다."],
    ["2", "블록체인의 기록은 되돌리기 어렵다 — 이는 강점이자 가장 큰 리스크다."],
    ["3", "이름이 아니라 '어떤 권리를 주는가'로 자산의 성격을 판단한다."],
    ["4", "개인키(시드문구)를 잃으면 자산도 잃는다. 보관 방식은 스스로 선택해야 한다."],
    ["5", "원금 보장·확정 수익 약속은 예외 없이 위험 신호다."],
  ];
  sums.forEach((su, i) => {
    const y = 1.72 + i * 0.86;
    card(s, M, y, 11.93, 0.72);
    goldCircle(s, M + 0.3, y + 0.14, 0.44, su[0], { size: 13 });
    s.addText(su[1], {
      x: M + 0.95, y, w: 10.7, h: 0.72,
      fontFace: BODY, fontSize: 14, color: NAVY, valign: "middle", margin: 0,
    });
  });
  s.addText("본 자료는 교육 목적으로 제작되었으며 특정 자산에 대한 투자 권유나 자문이 아닙니다.", {
    x: M, y: 6.25, w: 11.93, h: 0.35,
    fontFace: BODY, fontSize: 11.5, italic: true, color: SLATE, margin: 0,
  });
  notes(s, "질의응답 전에 5가지를 함께 소리 내어 확인하면 기억에 오래 남습니다.");
}

/* ---------- 17. 마무리 ---------- */
{
  const s = pres.addSlide();
  s.background = { color: NAVY_DEEP };
  s.addShape(pres.ShapeType.ellipse, {
    x: 10.2, y: 3.6, w: 4.6, h: 4.6,
    fill: { color: "24356E", transparency: 40 }, line: { width: 0 },
  });
  s.addShape(pres.ShapeType.ellipse, {
    x: -1.2, y: -1.2, w: 3.6, h: 3.6,
    fill: { color: "1B2A57" }, line: { width: 0 },
  });
  s.addShape(pres.ShapeType.ellipse, {
    x: 1.55, y: 0.85, w: 0.5, h: 0.5,
    fill: { color: GOLD }, line: { width: 0 },
  });

  s.addText("감사합니다", {
    x: M, y: 2.35, w: 9, h: 1.0,
    fontFace: HEAD, fontSize: 46, bold: true, color: WHITE, margin: 0,
  });
  s.addText("질문과 사례 공유는 언제든 환영합니다.", {
    x: M, y: 3.4, w: 9, h: 0.45,
    fontFace: BODY, fontSize: 16, color: ICE, margin: 0,
  });
  s.addShape(pres.ShapeType.line, {
    x: M, y: 4.15, w: 2.0, h: 0,
    line: { color: GOLD, width: 3 },
  });
  s.addText("더 알아보기 · 금융감독원 e-금융교육센터 | 한국은행 경제교육 | 각 거래소 투자자 보호 안내 페이지", {
    x: M, y: 4.4, w: 10.5, h: 0.4,
    fontFace: BODY, fontSize: 12.5, color: "9FB0D6", margin: 0,
  });
  s.addText("본 자료는 교육 목적으로 작성되었으며 투자 권유·자문이 아닙니다. 법령 및 제도는 변경될 수 있으므로 최신 정보를 확인하시기 바랍니다.", {
    x: M, y: 6.5, w: 11.5, h: 0.4,
    fontFace: BODY, fontSize: 10.5, color: "7E8DB3", margin: 0,
  });
  notes(s, "Q&A 시간을 충분히 확보하고, 사내 관련 정책(임직원 거래 제한 등)이 있다면 이 슬라이드에서 안내하세요.");
}

pres.writeFile({ fileName: "디지털자산_기초_교육자료.pptx" })
  .then(f => console.log("생성 완료:", f));
