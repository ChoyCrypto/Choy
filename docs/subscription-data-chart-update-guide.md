# 구독형 데이터 사이트 접근 및 차트 업데이트 가이드

## 0. 목적
사용자가 합법적으로 구독하고 로그인 권한을 보유한 데이터 사이트(Glassnode, Bloomberg Web,
CryptoQuant, Token Terminal 등)의 웹 화면을 활용해 주보에 필요한 최신 데이터를 확인하고
차트를 업데이트한다.

핵심 원칙:
1. 사용자가 이미 로그인한 브라우저 세션을 재사용한다.
2. 비밀번호, OTP, 쿠키, 세션 토큰을 코드나 파일에 저장하지 않는다.
3. 로그인 우회, CAPTCHA 우회, 접근제한 우회는 하지 않는다.
4. 화면에서 확인 가능한 데이터 또는 사이트가 제공하는 공식 다운로드 기능만 사용한다.
5. 수치를 임의로 추정하지 않는다.
6. 기존 Weekly의 지표 정의, 단위, 기간, 데이터 소스를 유지한다.

## 1. 필수 전제
구독형 사이트 접근이 필요한 경우 먼저 현재 환경에서 브라우저 자동화가 가능한지 확인한다.

사용 가능한 예:
- Playwright
- Chrome/Chromium browser automation
- Browser MCP
- Claude Code와 연결된 browser-use 도구
- 사용자의 기존 브라우저 프로필을 재사용할 수 있는 환경

브라우저 자동화 도구(또는 로그인 세션 재사용 수단)가 없으면 아래를 표시하고 수치를 임의로 생성하지 않는다.

```
[ACCESS REQUIRED]
이 데이터는 로그인된 구독 사이트에서 확인해야 합니다.
현재 Claude Code 환경에 로그인 세션을 사용할 수 있는 browser automation 도구가 필요합니다.
```

## 2. 로그인 세션 사용 원칙

허용
- 사용자가 직접 로그인해 둔 브라우저 프로필 사용
- 사용자가 직접 로그인 완료 후 작업 계속
- 이미 열려 있는 로그인된 탭 사용
- 공식 웹사이트의 Export / Download CSV 기능 사용
- 화면에 표시된 값을 읽어 데이터화

금지
- 비밀번호를 CLAUDE.md에 저장
- 비밀번호를 코드에 하드코딩
- OTP 자동 우회
- CAPTCHA 우회
- 세션 쿠키 복사·탈취
- 로그인 제한 우회
- 유료 API를 비인가 방식으로 호출
- 숨겨진 내부 API를 역공학해 접근제한 우회
- 다운로드 제한을 우회하는 스크래핑

로그인이 풀린 경우 자동으로 인증을 우회하지 않고 사용자에게 알린다.

```
로그인 세션이 만료되었습니다.
브라우저에서 직접 로그인한 뒤 다시 실행해 주세요.
```

## 3. Glassnode 사용 규칙

### STEP 1. Glassnode 접속
공식 Glassnode 사이트에 접속한다. 이미 로그인된 세션이 있으면 그대로 사용한다.
로그인되지 않은 경우 사용자의 직접 로그인을 기다린다.

### STEP 2. 필요한 지표 확인
기존 Weekly에서 사용 중인 지표 정의를 먼저 확인한다.

BTC 파생시장
- BTC Perpetual Futures Funding Rate
- BTC Perpetual Futures Open Interest
- BTC Options 25 Delta Skew
- BTC Options ATM Implied Volatility

BTC / ETH 시장
- BTC Price
- ETH Price
- ETH/BTC Ratio
- BTC Dominance 관련 지표

On-chain Metric
- Daily Active Addresses
- On-Chain Transfer Volume
- Exchange Netflow
- Percent Supply in Profit
- SOPR

기존 Weekly에 사용된 지표와 Glassnode 지표명이 완전히 동일한지 반드시 확인한다.
비슷해 보이는 다른 지표로 임의 대체하지 않는다.

## 4. 데이터 수집 우선순위

- **Priority 1. 공식 Export 기능** — Download CSV / Export CSV / Download Data / Export Chart.
  CSV를 받을 수 있으면 화면에서 숫자를 읽지 말고 CSV를 우선 사용한다.
- **Priority 2. 화면 데이터** — 차트 tooltip, 최신값 표시, 테이블, 데이터 패널 등
  사이트 화면에 공식적으로 표시되는 값.
- **Priority 3. 사용자 수동 제공** — 사용자가 내려받은 CSV/XLSX를 받아 처리.

절대 데이터를 추정하지 않는다.

## 5. 데이터 저장 규칙

```
/data
  /raw
    /glassnode
      btc_funding_rate.csv
      btc_open_interest.csv
      btc_option_skew.csv
      btc_implied_volatility.csv
      eth_btc.csv
      active_addresses.csv
      sopr.csv
  /processed
    weekly_tracker.xlsx
  /charts
    btc_funding_rate.png
    btc_open_interest.png
    btc_option_skew.png
    btc_implied_volatility.png
```

파일명에는 가능하면 지표명을 사용한다. 임시 파일과 최종 파일을 구분한다.

## 6. 기준일
주보가 금요일 발간되는 경우:
- 데이터 기준일: 원칙적으로 목요일
- 미국 데이터 집계가 늦으면 최신 이용 가능일
- 기준일이 서로 다르면 각 차트 하단 주석에 명시

```
주: Glassnode 데이터는 9/10 기준
```

## 7. 기존 차트 업데이트 원칙
새 차트를 매주 처음부터 설계하지 않는다. 기존 Weekly 차트의 제목, 축, 단위, 지표, 범례,
기간, 데이터 소스를 유지하고 최신 데이터만 추가한다.

기간은 Rolling Window 방식으로 유지한다.

```
지난주: 06/04 ~ 09/03
이번주: 06/11 ~ 09/10
```

최신 데이터를 추가하고 가장 오래된 구간을 제거한다.

## 8. Glassnode 차트별 작업

### Chart 1. BTC 무기한 선물 펀딩비와 BTC 가격
필요 데이터: BTC Perpetual Futures Funding Rate, BTC Price
검수: 펀딩비 단위 %, BTC 가격 단위 USD, 날짜 정렬, 결측치 확인

### Chart 2. BTC 무기한 선물 미결제약정과 BTC 가격
필요 데이터: BTC Perpetual Futures Open Interest, BTC Price
검수: Open Interest 단위가 USD인지 BTC인지 확인. 기존 Weekly가 십억 달러 기준이면 동일 환산.
BTC 가격은 우측 축.

### Chart 3. BTC 옵션 25 Delta Skew
필요 데이터: 1 Month 25 Delta Skew, 6 Month 25 Delta Skew
주의: Call/Put 기준이 다른 skew 지표와 혼동하지 않는다. 기존 Weekly의 부호 정의를 유지한다.

### Chart 4. BTC 옵션 ATM 내재변동성
필요 데이터: 1 Month ATM Implied Volatility, 3 Month ATM Implied Volatility
주의: Annualized IV 기준 확인. 기존 Weekly와 동일 단위 사용.

### Chart 5. ETH/BTC
필요 데이터: ETH Price, BTC Price
기존 Weekly 정의가 "1 ETH당 BTC 환산 가격"이면 `ETH/BTC = ETH_USD / BTC_USD`.
단, Glassnode에서 직접 동일 지표가 제공되면 기존 데이터 소스 정책에 따라 직접 지표를 우선 사용할 수 있다.

## 9. 데이터 추출 후 검증

날짜 검사
- 최신 날짜가 맞는가
- 시계열이 오름차순인가
- 중복 날짜가 없는가

단위 검사
- `0.006`이 원자료에서 decimal인지 percentage point인지 확인한다.
- 0.6%인지 0.006%인지 임의로 판단하지 않는다.

이상치 검사 (전주 대비 급격한 변화)
1. 원본 차트 재확인
2. 데이터 단위 재확인
3. 다른 시점 값과 비교
4. 필요하면 사용자에게 확인 요청

이상치를 임의로 수정하지 않는다.

## 10. 차트 작성
데이터 확보 후 Python 등으로 기존 Weekly와 동일한 지표 구성을 재현한다.
- 임의 수치 생성 금지
- 원자료 수정 금지
- 결측치는 임의 보간하지 않음
- 변환이 필요하면 계산식을 기록
- 데이터 소스를 차트 하단에 표시

```
자료: Glassnode, 한화투자증권 리서치센터
```

## 11. 작업 로그
각 주차마다 `/logs`에 아래 형식으로 남긴다.

```
[Weekly Data Update Log]

Publication Date:
Data Cut-off:
Source: Glassnode

Metric:
Glassnode page:
Raw file:
Latest observation:
Unit:
Transformation:
Output chart:
Status:
```

예시:

```
Metric: BTC Perpetual Futures Open Interest
Glassnode page: Futures > Open Interest
Raw file: /data/raw/glassnode/btc_open_interest.csv
Latest observation: 2026-09-10
Unit: USD
Transformation: USD → USD bn
Output chart: /data/charts/btc_open_interest.png
Status: Complete
```

## 12. 브라우저 자동화 작업 순서
1. 브라우저 실행
2. 기존 사용자 프로필/로그인 세션 사용
3. Glassnode 접속
4. 로그인 상태 확인
5. 필요한 지표 페이지 이동
6. 지표명 및 단위 확인
7. 기간 설정
8. 공식 Export 가능 여부 확인
9. 가능하면 CSV 다운로드
10. 다운로드 파일 확인
11. Python으로 데이터 정리
12. 기존 차트 업데이트
13. 최신값·단위·날짜 검증
14. 결과 저장

## 13. 사용자 개입이 필요한 상황
자동으로 우회하지 않고 사용자에게 요청한다.

로그인 필요
```
Glassnode 로그인 세션이 없습니다.
브라우저에서 직접 로그인해 주세요.
로그인 완료 후 이어서 진행하겠습니다.
```

MFA 필요
```
Glassnode에서 추가 인증이 필요합니다.
직접 인증을 완료해 주세요.
```

다운로드 권한 없음
```
현재 구독 플랜에서는 해당 지표의 CSV Export가 제한되어 있습니다.
화면에서 확인 가능한 데이터만 사용할지, 사용자가 직접 파일을 제공할지 선택이 필요합니다.
```

지표 접근 권한 없음
```
해당 지표는 현재 계정 권한에서 접근할 수 없습니다.
다른 지표로 임의 대체하지 않겠습니다.
```

## 14. Weekly Tracker 자동 업데이트 명령
사용자가 "이번주 Weekly Tracker 업데이트해줘" 라고 요청하면 아래를 실행한다.

1. 기존 Weekly 파일 확인
2. 기존 Tracker 지표 목록 확인
3. 기존 데이터 소스 확인
4. Glassnode 로그인 세션 확인
5. 필요한 지표 다운로드
6. 기준일 통일
7. 기존 차트 기간 유지
8. 데이터 추가
9. 차트 업데이트
10. 최신값 검수
11. 기준일 및 자료 문구 업데이트
12. 변경 내역 요약

## 15. 최종 결과 보고

```
Weekly Tracker Update

기준일: 2026-09-10

완료
- BTC Funding Rate
- BTC Open Interest
- BTC Option 25 Delta Skew
- BTC ATM IV
- ETH/BTC
- Daily Active Addresses
- SOPR

확인 필요
- BTC Dominance: Bloomberg 기준 데이터 필요
- BTC ETF Flow: Bloomberg 기준 데이터 필요

변경 파일
- ...
```

## 16. 가장 중요한 원칙
구독형 데이터 사이트는 사용자의 정상적인 로그인 권한 범위 내에서만 사용한다.
목표는 로그인 제한을 우회하는 것이 아니라, 사용자가 직접 구독하고 로그인한 데이터 서비스를
반복적인 주보 작성 과정에서 효율적으로 활용하는 것이다.
로그인·권한·데이터 다운로드가 불가능하면 임의로 수치를 만들어 채우지 않는다.
