# 디지털자산 Weekly 차트 생성기

주보(디지털자산 Weekly) 3장 **Weekly Tracker** 에 들어가는 차트를 주보 포맷 그대로
PNG 로 뽑아준다. 2026.09.04 자 주보를 기준으로 구성·단위·계열명을 맞췄다.

## 만들어지는 차트 (13종)

| 파일 | 주보 위치 | 출처 |
|---|---|---|
| `p4_stablecoin_share.png` | 스테이블코인 시가총액 점유율 | DefiLlama (CSV) |
| `p5_btc_eth_price.png` | BTC 및 ETH 가격 | Glassnode |
| `p5_etf_btc_spot_flow.png` | 미국 BTC 현물 ETF 일별 자금 유출입 | Bloomberg (CSV) |
| `p5_etf_eth_spot_flow.png` | 미국 ETH 현물 ETF 일별 자금 유출입 | Bloomberg (CSV) |
| `p5_etf_btc_futures_flow.png` | 미국 BTC 선물 ETF 일별 자금 유출입 | Bloomberg (CSV) |
| `p6_btc_funding_rate.png` | BTC 무기한 선물 펀딩비와 BTC 가격 | Glassnode |
| `p6_btc_open_interest.png` | BTC 무기한 선물 미결제약정과 BTC 가격 | Glassnode |
| `p6_btc_atm_iv.png` | BTC 옵션 ATM 내재변동성(1·3개월) | Glassnode |
| `p6_btc_25delta_skew.png` | BTC 옵션 25 Delta Skew(1·6개월) | Glassnode |
| `p7_btc_dominance.png` | BTC 도미넌스 | Glassnode |
| `p7_eth_btc_ratio.png` | ETH/BTC 비율 | Glassnode |
| `p7_altcoin_marketcap.png` | 알트코인 시가총액 | TradingView TOTAL2 (CSV) |
| `p7_btc_correlation.png` | BTC 30일 나스닥·금·달러인덱스 상관계수 | Bloomberg (CSV) |

## 먼저 지표 경로 검증 (권장)

```bash
python verify.py                      # 설정된 지표 9종을 한 번에 확인
python verify.py --search dominance   # 실제 지표 경로를 키워드로 검색
python verify.py --path market/price_usd_close
```

`/v1/metadata/metric` 로 경로 유효성과 플랜 접근 권한(tier)을 미리 확인한다.
`✗` 는 경로가 틀린 것, `!` 는 상위 플랜 전용이라 CSV 로 넣어야 하는 것이다.

Studio 차트 URL 과 API 경로는 다음과 같이 대응한다.

```
studio.glassnode.com/charts/market.PriceUsdClose?a=BTC
api.glassnode.com/v1/metrics/market/price_usd_close?a=BTC&c=native&i=24h
```

점 뒤 CamelCase 를 snake_case 로 바꾸면 되지만, 숫자가 섞인 이름
(`Options25DeltaSkew1Month`)은 끊는 위치가 모호하다. 그럴 때는 `--search` 를 쓰자.

## 실행

```bash
pip install -r requirements.txt

# Glassnode 계열을 API 로 받을 경우 (Advanced 이상 플랜 필요)
export GLASSNODE_API_KEY=발급받은키

python build.py --date 2026-09-11        # 주보 공표일
```

- 차트 구간은 공표일 기준 직전 3개월 (`--months` 로 변경).
- 결과는 `out/` 에 300dpi PNG 로 저장된다. 파워포인트에 그대로 붙이면 된다.
- 특정 차트만 다시 만들 때: `python build.py --date 2026-09-11 --only btc_skew`

## API 키가 없을 때

`data/` 에 CSV 를 넣어두면 API 없이도 동작한다. Glassnode 웹 차트 우측 상단의
다운로드 버튼으로 받은 CSV 를 `data/<계열키>.csv` 로 저장하면 그대로 읽는다.
계열키와 열 구성은 [`data/README.md`](data/README.md) 참고.

Bloomberg·TradingView·DefiLlama 계열(ETF 자금흐름, 알트코인 시가총액, 상관계수,
스테이블코인 점유율)은 Glassnode 에 없는 데이터라 항상 CSV 로 넣어야 한다.
데이터가 없는 차트는 건너뛰고, 무엇이 없는지 실행 끝에 알려준다.

## 한글 라벨

맑은 고딕(Windows) / AppleGothic(macOS) / 나눔고딕 중 하나가 설치돼 있으면 한글
라벨로 그려진다. 없으면 자동으로 영문 라벨로 대체하고 안내 문구를 띄운다.
