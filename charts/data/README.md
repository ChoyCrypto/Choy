# data/

차트 원본 데이터를 두는 곳. 파일명은 `charts.py` 의 계열 키와 같아야 한다.
첫 열은 날짜, 나머지 열은 값. Glassnode 웹 다운로드 CSV 를 그대로 넣으면 된다.

## Glassnode API 로 자동 생성되는 파일
`GLASSNODE_API_KEY` 가 있으면 `build.py` 실행 시 아래 파일이 자동으로 받아져 캐시된다.
다시 받으려면 파일을 지우면 된다.

| 파일 | 내용 |
|---|---|
| `btc_price.csv` | BTC 종가 |
| `eth_price.csv` | ETH 종가 |
| `btc_funding.csv` | BTC 무기한 선물 펀딩비 |
| `btc_oi.csv` | BTC 무기한 선물 미결제약정 |
| `btc_iv_1m.csv`, `btc_iv_3m.csv` | ATM 내재변동성 |
| `btc_skew_1m.csv`, `btc_skew_6m.csv` | 25 Delta Skew |
| `btc_dominance.csv` | BTC 도미넌스 |

## 직접 채워야 하는 파일 (Glassnode 밖 출처)

| 파일 | 출처 | 열 구성 |
|---|---|---|
| `etf_btc_spot_flow.csv` | Bloomberg | `date,value` (백만 달러) |
| `etf_eth_spot_flow.csv` | Bloomberg | `date,value` (백만 달러) |
| `etf_btc_futures_flow.csv` | Bloomberg | `date,value` (백만 달러) |
| `altcoin_mcap.csv` | TradingView TOTAL2 | `date,value` (십억 달러 또는 달러) |
| `btc_correlation.csv` | Bloomberg | `date,nasdaq,gold,dxy` |
| `stablecoin_share.csv` | DefiLlama | `date,USDT,USDC,USDS,DAI,USDe,기타` (%) |

예시:

```csv
date,value
2026-06-04,123.4
2026-06-05,-58.1
```
