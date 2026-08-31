# 03. 예상 데이터 출처 (Data Sources)

**작성일**: 2026-08-31
**중요**: 아래 엔드포인트·요금·한도는 **웹 검색 및 공개 문서 기준의 "예상" 이며, 본 환경에서 실제 호출로 검증되지 않았다** (사유는 `docs/04_data_availability.md` §4.1). 각 항목의 `검증상태` 를 반드시 확인하고, 수집 착수 시 `src/verify_sources.py` 로 실측 후 본 문서를 갱신한다.

**검증상태 표기**
- `✅ 실측` — 본 프로젝트에서 직접 호출하여 응답·스키마 확인 완료
- `🔎 문서` — 공개 문서/검색 결과 기준. **미검증**
- `❓ 불확실` — 서비스 존폐·요금 변경 가능성 있음. 사용 전 반드시 확인

---

## 3.1 매출·수수료 (1순위 데이터)

| 소스 | 엔드포인트(예상) | 무료 여부 | 커버리지 | 검증상태 | 비고 |
|---|---|---|---|---|---|
| **DefiLlama Fees & Revenue** | `https://api.llama.fi/overview/fees`<br>`https://api.llama.fi/summary/fees/{protocol}?dataType=dailyFees\|dailyRevenue\|dailyHolderRevenue` | **무료·키 불필요** | 체인·프로토콜 광범위, 일간 전 이력 | 🔎 문서 | **주 소스.** 어댑터 오픈소스라 정의 감사 가능(§3.6) |
| **DefiLlama Pro** | `https://pro-api.llama.fi/{key}/...` | 유료 (~$300/월, 🔎) | 추가 엔드포인트·높은 한도 | ❓ 불확실 | 무료로 충분할 가능성 높음. 우선 무료로 시도 |
| **growthepie** | `https://api.growthepie.xyz/...` | 무료 (오픈소스) | **L2 특화**: 수수료, L1 DA 비용, 활성주소 | 🔎 문서 | ⭐ **L2의 `l1_data_cost_usd` 확보에 핵심.** 무료 대안 1순위 |
| **Dune Analytics** | `https://api.dune.com/api/v1/query/{id}/results` | 무료 티어 (크레딧 제한) | SQL로 임의 정의 산출 가능 | 🔎 문서 | 정의 통제력 최고. 크레딧·쿼리 유지보수 부담 |
| **Flipside Crypto** | ShroomDK / REST | 무료 티어 | 주요 체인 온체인 SQL | ❓ 불확실 | Dune 대체 |
| **Token Terminal** | REST | **유료** (기관 요금) | 정제된 매출 지표 | ❓ 불확실 | 무료 대체 = DefiLlama + growthepie |
| **Artemis** | `https://api.artemisxyz.com/...` | 무료 티어(키 필요) | 체인 매출·활동 지표 | 🔎 문서 | 교차검증용 |
| **ultrasound.money** | 공개 API/덤프 | 무료 | **ETH 소각·발행 정밀 데이터** | 🔎 문서 | ETH 기준선(benchmark) 검증에 유용 |
| **체인별 익스플로러** | Etherscan / Solscan / Arbiscan 등 | 무료 티어(키 필요) | 소각·공급·수수료 원장 | 🔎 문서 | 최종 검증(ground truth) 용도 |

### 소각·바이백·스테이킹 분배 (TAR 구성요소)
| 항목 | 출처 | 등급 | 비고 |
|---|---|---|---|
| 소각 | DefiLlama `dailyHolderRevenue` + 체인별 익스플로러 + ultrasound.money(ETH) | B | 3소스 교차검증 |
| 바이백 | **정형 소스 없음.** 공식 블로그·거버넌스 포럼·공시 수작업 수집 | **C/D** | `data/raw/reference/buyback_events.csv` 로 수작업 관리, 출처 URL 필수 |
| 수수료 재원 스테이킹 분배 | 체인 문서 + DefiLlama holder revenue | **C** | ⚠️ 발행 재원과 분리 여부를 체인별로 판정. 불가 시 결측 |

---

## 3.2 가격·시가총액·공급량

| 소스 | 엔드포인트(예상) | 무료 여부 | 제공 | 검증상태 | 비고 |
|---|---|---|---|---|---|
| **DefiLlama Coins** | `https://coins.llama.fi/chart/{coins}`<br>`https://coins.llama.fi/prices/historical/{ts}/{coins}` | **무료·키 불필요**, ~500req/5min | **가격 전 이력** | 🔎 문서 | ⭐ **가격 문제의 무료 해법.** 시총은 미제공 |
| **CoinGecko Demo(무료)** | `/coins/{id}/market_chart?days=…` | 무료, 100 calls/min, 10k/월 | 가격·**시총**·거래량 | 🔎 문서 | ⚠️ **과거 365일로 제한** — 본 연구 최대 병목 |
| **CoinGecko 유료** | 동일 | **$35/월~** (🔎) | 전 이력 시총 | 🔎 문서 | ⭐ **가장 저렴·확실한 병목 해소책** |
| **CoinMarketCap** | `/v1/cryptocurrency/quotes/historical` | 무료 티어 존재하나 **historical 엔드포인트는 상위 플랜일 가능성** | 가격·시총 | ❓ 불확실 | 사용 전 반드시 실측 |
| **CoinLore** | 무료·키 불필요 | 무료 | 시총·거래량, OHLCV 365일 | ❓ 불확실 | 보조 |
| **거래소 (Binance 등) klines** | 공개 REST | 무료 | **가격 전 이력** (시총 없음) | 🔎 문서 | 가격 3차 대안. 페어 매핑 필요 |
| **yfinance (`XXX-USD`)** | 무료 | 무료 | 가격 전 이력 | 🔎 문서 | 가격 4차 대안 |
| **Messari / Kaiko / Amberdata / CoinAPI** | REST | **유료** | 정제 시총·공급 | ❓ 불확실 | 예산 있을 때만 |

### ⚠️ 시가총액 장기 이력 — 본 프로젝트의 병목
무료로 **가격**은 전 이력 확보가 가능하나(**DefiLlama Coins**), **유통 시가총액의 장기 이력**은 무료 소스가 취약하다. 해법 3안:

| 안 | 내용 | 비용 | 장단점 |
|---|---|---|---|
| **A (권장)** | CoinGecko 유료 최저 플랜으로 전 이력 시총 확보 | ~$35/월 × 2~3개월 | 가장 저렴·확실. **1회성 수집 후 해지 가능** |
| **B (무료)** | `mcap = 가격(DefiLlama, 무료) × 유통공급량(체인별 재구성)` | 0원 / 높은 공수 | 공급량을 온체인·발행스케줄로 재구성. 체인별 편차 큼, 검증 부담 |
| **C (무료·보완)** | 지금부터 CoinGecko 무료로 **매월 스냅샷 아카이브 축적** | 0원 | 미래 데이터만 해결. 과거 미해결 → 단독으로는 불충분 |

**방침**: **B를 기본으로 착수**하되, B의 공급량 재구성이 주요 체인의 30% 이상에서 실패하면 **A로 전환을 건의**한다. C는 A/B와 무관하게 즉시 병행 시작한다(향후 재현성 자산).

---

## 3.3 공급량·발행·언락

| 소스 | 제공 | 무료 여부 | 검증상태 |
|---|---|---|---|
| **DefiLlama Emissions** | 토큰 언락 스케줄 | 무료 | 🔎 문서 |
| **CoinGecko** | 유통/총/최대 공급 (현재 시점) | 무료 | 🔎 문서 |
| **체인 익스플로러 / RPC** | 특정 블록 시점 `totalSupply` | 무료(키) | 🔎 문서 | ⭐ 안 B의 핵심 수단 |
| **TokenUnlocks / CryptoRank** | 언락 일정 | 부분 무료 | ❓ 불확실 |
| **인센티브 배포액** | — | — | **정형 소스 없음 (등급 D)** → `net_supply_growth` 대용 (`docs/02_variables.md` §2.3) |

---

## 3.4 TVL·활동 지표

| 소스 | 엔드포인트(예상) | 무료 | 제공 | 검증상태 |
|---|---|---|---|---|
| DefiLlama | `/v2/chains`, `/v2/historicalChainTvl/{chain}` | 무료 | 체인 TVL 전 이력 | 🔎 문서 |
| DefiLlama | `/stablecoins`, `/stablecoincharts/{chain}` | 무료 | 스테이블코인 잔액 | 🔎 문서 |
| DefiLlama | `/overview/dexs/{chain}` | 무료 | DEX 거래대금 | 🔎 문서 |
| growthepie / Artemis / Dune | — | 무료 티어 | 활성주소·트랜잭션 | 🔎 문서 |

## 3.5 시장요인·무위험수익률

| 소스 | 제공 | 무료 | 검증상태 |
|---|---|---|---|
| FRED `DGS1MO` | 1개월 미국채 수익률 | 무료 | 🔎 문서 |
| BTC/ETH 가격 | DefiLlama Coins / 거래소 | 무료 | 🔎 문서 |
| 시장요인 | **본 패널로 자체 산출** (시총가중) | — | 외부 의존 없음 |

---

## 3.6 소스 선택 원칙

1. **무료·키 불필요 우선**: DefiLlama 계열을 1차 소스로 삼아 재현성과 접근장벽을 최소화한다.
2. **핵심 변수는 2소스 교차검증**: `fees_gross_usd`, `burn_usd`, `mcap_circ_usd` 는 반드시 독립 소스로 대조하고, 괴리율을 `output/tables/source_reconciliation.csv` 에 보고한다. 괴리 10% 초과 체인-월은 플래그.
3. **정의 감사**: DefiLlama의 체인별 fee 어댑터 소스코드(공개 저장소)를 직접 읽어 "무엇이 매출로 집계되는지"를 확인하고 `docs/adapter_audit.md` 에 체인별로 기록한다. **이 감사 없이 `revenue` 필드를 그대로 쓰지 않는다** (§05 함정 7).
4. **유료 소스 사용 시**: 반드시 무료 대체안과 그 품질 손실을 병기하고, 유료 데이터 없이도 파이프라인이 완주되도록(해당 변수 결측 허용) 설계한다.
5. **원본 불변**: 모든 응답은 가공 없이 `data/raw/` 에 저장하고 `.meta.json` 을 동반한다.

---

## 3.7 실측 검증 절차 (수집 착수 시 최초 실행)

`src/verify_sources.py` 가 소스별로 다음을 수행하고 `logs/source_verification_<date>.json` + `docs/03_data_sources.md` 갱신용 표를 출력한다.

1. 인증 없이 200 응답이 오는가
2. 응답 스키마의 실제 필드명 (문서와 일치하는가)
3. **실제 제공되는 최장 과거 시점** (문서상 한도와 실제 한도 대조)
4. 관측된 rate limit (429 발생 지점)
5. 대표 체인 1개의 알려진 값과 대조 (예: ETH 특정 월 소각량)

이 스크립트의 출력이 나오기 전까지는 **어떤 소스도 "확보됨"으로 간주하지 않는다.**

---

## 참고 URL (검색 기준, 미검증)
- DefiLlama Pro/요금: https://docs.llama.fi/pro-api
- DefiLlama Coin Prices API: https://docs.llama.fi/coin-prices-api
- CoinGecko API 요금: https://www.coingecko.com/en/api/pricing
- CoinGecko 과거 데이터 granularity: https://support.coingecko.com/hc/en-us/articles/4538747001881-What-granularity-do-you-support-for-historical-data
- CoinMarketCap API 문서: https://coinmarketcap.com/api/documentation/
- CoinLore 무료 API: https://www.coinlore.com/cryptocurrency-data-api
