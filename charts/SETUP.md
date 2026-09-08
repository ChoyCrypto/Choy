# 최초 1회 세팅 및 매주 금요일 작업 순서

## 왜 원격에서는 안 되는가

Claude Code 를 웹/앱에서 실행하면 격리된 클라우드 컨테이너에서 돌기 때문에,

1. 최윤영님 크롬의 Glassnode 로그인 세션을 쓸 수 없고 (브라우저 자체에 접근 불가),
2. 이 환경의 아웃바운드 정책이 `studio.glassnode.com` 과 `api.glassnode.com` 을
   모두 차단한다 (CONNECT 403).

그래서 **차트 생성은 최윤영님 PC 에서 돌려야 한다.** 아래 세팅을 한 번 해두면
매주 명령어 한 줄이면 된다.

## 최초 1회

### 1. Python 과 이 저장소 준비

```bash
git clone https://github.com/ChoyCrypto/Choy.git
cd Choy/charts
pip install -r requirements.txt
```

### 2. Glassnode API 키 발급

Glassnode Studio 로그인 → 우측 상단 프로필 → **Account Settings → API Keys**
→ Generate New API Key.

주의: 주보 3장에 쓰는 파생 지표(펀딩비, 미결제약정, ATM IV, 25 Delta Skew)는
상위 플랜에서만 API 로 열린다. 웹 화면에서는 보이는데 API 는 402/403 이 뜨면
플랜 문제이니, 그 계열만 웹에서 CSV 로 받아 `data/` 에 넣으면 된다.

```bash
# Windows PowerShell
setx GLASSNODE_API_KEY "발급받은키"
# macOS / Linux — ~/.zshrc 또는 ~/.bashrc 에 추가
export GLASSNODE_API_KEY="발급받은키"
```

### 3. 한글 폰트 확인

맑은 고딕(Windows) / AppleGothic(macOS) 이 있으면 자동으로 한글 라벨이 나온다.
없으면 영문 라벨로 대체되고 실행 시 안내가 뜬다.

## 매주 금요일

### 1. Glassnode 밖 데이터 4종을 CSV 로 채운다

이 계열들은 주보 각주대로 Glassnode 가 아니라 다른 출처라 자동화가 안 된다.

| 파일 | 어디서 |
|---|---|
| `data/etf_btc_spot_flow.csv` | Bloomberg |
| `data/etf_eth_spot_flow.csv` | Bloomberg |
| `data/etf_btc_futures_flow.csv` | Bloomberg |
| `data/altcoin_mcap.csv` | TradingView TOTAL2 |
| `data/btc_correlation.csv` | Bloomberg |
| `data/stablecoin_share.csv` | DefiLlama (해당 주 이슈에 쓸 때만) |

열 구성은 `data/README.md` 참고. 지난주 파일에 이번 주 행만 덧붙이면 된다.

### 2. Glassnode 캐시를 비운다

```bash
rm -f data/btc_*.csv data/eth_price.csv
```

(캐시가 남아 있으면 지난주 데이터로 그린다.)

### 3. 실행

```bash
./weekly.sh              # 이번 주 금요일 기준, 직전 3개월
./weekly.sh 2026-09-11   # 날짜 직접 지정
```

`out/` 에 300dpi PNG 가 생긴다. PPT 에 그대로 붙이면 된다.
데이터가 빠진 차트는 건너뛰고 무엇이 없는지 끝에 알려준다.

## 더 자동화하고 싶다면

Claude Code 를 **최윤영님 PC 터미널에서** 실행하면 (`npm i -g @anthropic-ai/claude-code`
후 `claude`), 그때는 로컬 네트워크를 쓰므로 Glassnode 호출과 차트 생성, 데이터
이상치 확인까지 대화로 시킬 수 있다. 크롬 세션은 여전히 못 쓰지만 API 키로 충분하다.

## 사내망에서 SSL 인증서 에러가 날 때

금융사 사내망은 HTTPS 를 중간에서 복호화·재서명하는 경우가 많다. 이때 이런 에러가 난다.

```
SSLError: certificate verify failed: self-signed certificate in certificate chain
```

지표 경로 문제가 아니라 **요청이 Glassnode 까지 도달하지 못한 것**이다. 사내 루트
인증서는 윈도우 인증서 저장소에 이미 등록돼 있으므로, 파이썬이 그 저장소를 쓰게 하면 된다.

```powershell
python -m pip install truststore
python verify.py
```

`requirements.txt` 에 포함돼 있어 재설치하면 자동으로 깔린다. 실행 시 첫 줄에
`TLS: OS 인증서 저장소 사용 (truststore)` 이 찍히면 적용된 것이다.

그래도 안 되면 사내 루트 인증서를 `.pem` 으로 내보내 직접 지정한다.

```powershell
$env:REQUESTS_CA_BUNDLE = "C:\경로\corp-root.pem"
```

인증서 검증을 끄는 방법(`verify=False`)은 통신 내용이 노출될 수 있으므로 쓰지 않는다.
