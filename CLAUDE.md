# Choy

주보(Weekly) 및 리서치 자료 작성을 위한 저장소.

## 디렉터리
- `reports/` — 발간 리포트 원고 (Markdown)
- `docs/` — 작업 가이드
- `data/raw/`, `data/processed/`, `data/charts/` — 주보 데이터 및 차트 (생성 시)

## 구독형 데이터 사이트 / 차트 업데이트
Glassnode, Bloomberg Web, CryptoQuant, Token Terminal 등 구독형 사이트의 데이터를
사용하거나 Weekly Tracker 차트를 업데이트할 때는 반드시
[docs/subscription-data-chart-update-guide.md](docs/subscription-data-chart-update-guide.md)를 따른다.

요약 원칙:
- 사용자가 이미 로그인한 브라우저 세션만 재사용하고, 비밀번호·OTP·쿠키·세션 토큰은 저장하지 않는다.
- 로그인/CAPTCHA/접근제한 우회는 하지 않는다.
- 공식 Export 기능 또는 화면에 표시된 값만 사용한다.
- 데이터를 확보하지 못하면 수치를 임의로 생성하지 않고 `[ACCESS REQUIRED]`를 표시한다.
- 기존 Weekly의 지표 정의, 단위, 기간, 데이터 소스를 유지하고 최신 데이터만 추가한다.
