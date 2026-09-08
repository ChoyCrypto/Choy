# Choy — 리서치 주보 작업 저장소

## 디렉터리
- `reports/` — 발간 리포트(마크다운)
- `data/raw/<source>/` — 다운로드한 원본 데이터(CSV). 가공 금지
- `data/processed/` — 가공 산출물(weekly_tracker.xlsx 등)
- `data/charts/` — 최종 차트 이미지(PNG)
- `logs/` — 주차별 Weekly Data Update Log
- `docs/` — 작업 가이드

## 구독형 데이터 사이트 / Weekly Tracker
구독 사이트(Glassnode, Bloomberg Web, CryptoQuant, Token Terminal 등) 데이터로 차트를
업데이트할 때는 반드시 [docs/subscription-data-chart-update-guide.md](docs/subscription-data-chart-update-guide.md)를
따른다. 요약된 불변 규칙:

1. 사용자가 이미 로그인한 브라우저 세션만 재사용한다. 로그인/CAPTCHA/접근제한 우회 금지.
2. 비밀번호, OTP, 쿠키, 세션 토큰을 코드나 파일에 저장하지 않는다.
3. 공식 Export(CSV) → 화면 표시값 → 사용자 수동 제공 순으로 데이터를 얻는다.
4. 수치를 임의로 추정·생성·보간하지 않는다. 불가능하면 `[ACCESS REQUIRED]`로 보고한다.
5. 기존 Weekly의 지표명, 단위, 기간(Rolling Window), 범례, 데이터 소스를 그대로 유지하고
   최신 데이터만 추가한다. 유사 지표로 임의 대체하지 않는다.
6. 차트 하단 출처 문구 유지: `자료: Glassnode, 한화투자증권 리서치센터`
7. 매 주차 작업 로그를 `logs/`에 남긴다.

## 실행 환경 메모
원격 세션 컨테이너에는 Playwright + Chromium이 설치되어 있으나 **사용자의 로그인된 브라우저
프로필은 존재하지 않는다.** 따라서 구독 사이트 데이터가 필요하면 가이드 §1의 `[ACCESS REQUIRED]`
문구로 보고하고, 사용자가 직접 내려받은 CSV/XLSX를 `data/raw/`에 넣어 주기를 요청한다.
데이터 가공에 pandas/matplotlib가 필요하면 먼저 설치 여부를 확인한다(기본 미설치).
