# 변수 정의서 (Variable Dictionary)

**작성일**: 2026-08-31
**적용 표본**: `docs/08_sample_definition.md` (12개 네트워크, 2021-01 ~ 2026-07, 월간)
**지위**: 본 문서가 **변수 정의의 유일한 권위 문서**다. `docs/02_variables.md` 는 설계 단계 초안으로, 충돌 시 본 문서를 따른다.

---

## 0. 표기 규칙

- **패널 키**: `(chain_id, month_end)` — 월말 UTC. 유량은 월 합계, 저량은 월말 스냅샷.
- **통화**: 명시 없으면 USD. **USD 환산 변수는 반드시 네이티브 토큰 단위 쌍변수를 함께 보유**한다(가격 순환성 진단, §10.1).
- **출처 표기**: `DL`=DefiLlama, `DLC`=DefiLlama Coins, `CG`=CoinGecko, `GP`=growthepie, `EXP`=체인 익스플로러/RPC, `DUNE`=Dune, `FRED`=세인트루이스 연준, `REF`=수작업 기준정보(`data/raw/reference/`)
- **확보난이도**: **A** 무료 직접 / **B** 무료·가공 필요 / **C** 유료 표준·무료 대체는 품질손실 / **D** 체계적 확보 불가

> ⚠️ 모든 외부 출처는 `docs/04_data_availability.md` §4.1 의 네트워크 제약으로 **본 환경에서 미검증**이다. Phase 2.0(`verify_sources.py`) 이후 본 문서의 출처 열을 갱신한다.

---

## 1. 수수료·매출 계층 — 개념 폭포 (Fee Waterfall)

**본 연구에서 "수수료(fee)"와 "매출(revenue)"은 결코 혼용하지 않는다.** 아래 항등식이 모든 정의의 기준이다.

```
사용자 수수료  user_fees_usd
  │
  ├─(−) 외부 공급자 지급  external_supplier_cost_usd
  │        ├─ L2의 L1 데이터가용성(DA)·증명 비용   l1_data_cost_usd
  │        ├─ 검증자 커미션 (서비스 대가)          validator_commission_usd
  │        └─ LP·기타 외부 공급자                  other_supplier_cost_usd
  ▼
프로토콜 매출  protocol_revenue_usd
  = burned_usd + treasury_fee_usd + staker_fee_share_usd
  │
  ├─(−) 재단·트레저리 귀속분  treasury_fee_usd   (토큰 보유자 귀속 아님)
  ├─(+) 바이백 집행액        buyback_usd        (매출 외 재원 포함 가능)
  ▼
토큰 보유자 가치 포착액  holder_value_capture_usd
  = burned_usd + buyback_usd + staker_fee_share_usd
  │
  ├─(−) 토큰 인센티브  token_incentives_usd  (신규 발행)
  ▼
순수익 (프로토콜 수준)  net_earnings_usd = protocol_revenue_usd − token_incentives_usd
순경제가치 (보유자 수준) nev_usd          = holder_value_capture_usd − token_incentives_usd
```

### 1.1 "검증자"의 이중성 — 정의 충돌 해소

사용자 정의는 검증자를 **외부 공급자**(매출에서 제외)로 규정하는 동시에 **스테이커 귀속 수익**을 가치 포착액에 포함한다. 두 진술은 다음과 같이 분리하면 모순 없이 성립한다.

| 구분 | 성격 | 처리 |
|---|---|---|
| **검증자 커미션** (`validator_commission_usd`) | 노드 운영이라는 **서비스에 대한 대가**. 토큰 보유와 무관하게 발생 | **외부 공급자 지급** → 매출에서 차감 |
| **스테이커 귀속분** (`staker_fee_share_usd`) | 토큰을 보유·위임한 대가로 받는 **자본 수익** | **토큰 보유자 귀속** → 매출·포착액에 포함 |

**측정식**: `staker_fee_share_usd = (검증자·스테이커 배분 수수료 총액) × (1 − 평균 커미션율)`
**측정 한계**: 평균 커미션율은 체인별·시점별로 변동하며 정밀 확보가 어렵다(등급 C). 확보 실패 시 `REF` 에 기록한 **체인별 상수 커미션율**을 사용하고, 커미션율 ±50% 변동에 대한 민감도를 R10에 보고한다.

> ⚠️ **스테이커 귀속분을 포착액에서 제외한 사양(`holder_value_capture_strict = burned + buyback`)을 강건성 R10에 반드시 병기**한다. 스테이킹 수익은 자본 락업을 요구하므로 소각·바이백과 경제적 성격이 다르다는 반론이 가능하기 때문이다.

### 1.2 수수료·매출 변수표

| 변수 | 정의 | 단위 | 계산식 | 데이터 출처 | 대체 출처 | 주의사항 |
|---|---|---|---|---|---|---|
| `user_fees_usd` | **사용자 수수료.** 이용자가 네트워크에 지급한 총수수료(기본수수료+우선순위수수료). MEV 팁 포함 여부는 체인별 명시 | USD | 일별 합계 → 월 합계 | `DL` `/summary/fees/{chain}?dataType=dailyFees` (A) | `GP`(L2), `DUNE`, `EXP` | 어댑터 개시 이전 구간은 **0이 아니라 결측**(§10.2). MEV 포함 여부가 제공업체별로 상이 → §9 표준화 필수 |
| `user_fees_native` | 동일 항목의 **네이티브 토큰 단위** | token | `Σ_일(user_fees_usd_d ÷ price_d)` 또는 온체인 직접 집계 | `EXP`, `DUNE` (B) | USD÷일별가격 역산 | ⭐ **가격 순환성(§10.1) 진단의 유일한 수단. 필수 확보.** 역산 시 일별 가격을 써야 하며 월평균가 사용 금지 |
| `l1_data_cost_usd` | L2가 L1에 지불한 DA·calldata·blob·증명 비용 | USD | 일별 합계 → 월 합계 | `GP` (B) | `DUNE`, `EXP` | L2 전용(L1은 0). **EIP-4844(2024-03) 전후 구조적 단절**(§8.9) |
| `validator_commission_usd` | 검증자가 서비스 대가로 수취한 커미션 | USD | `수수료배분총액 × 평균커미션율` | `REF` + `EXP` (C) | 체인 문서 상수율 | 정밀 확보 난이도 높음. 상수율 사용 시 민감도 분석 필수(§1.1) |
| `other_supplier_cost_usd` | LP 등 기타 외부 공급자 지급 | USD | 체인별 정의 | `REF` (C/D) | — | 체인 레벨에서는 대부분 0. DeFi 프로토콜 분석 시에만 유의 |
| `external_supplier_cost_usd` | 외부 공급자 지급 합계 | USD | `l1_data_cost_usd + validator_commission_usd + other_supplier_cost_usd` | 파생 | — | |
| **`protocol_revenue_usd`** | **프로토콜 매출·네트워크 수익.** 수수료 중 외부 공급자에게 지급되지 않고 프로토콜 또는 토큰 보유자에게 귀속되는 금액 | USD | `burned_usd + treasury_fee_usd + staker_fee_share_usd`<br>(항등 검증: `= user_fees_usd − external_supplier_cost_usd`) | 파생 (B) | — | ⚠️ **제공업체의 `revenue` 필드를 그대로 쓰지 않는다**(§9). 두 계산 경로의 괴리가 5% 초과 시 플래그 |
| `burned_usd` | 수수료 재원으로 소각된 토큰의 USD 가치 | USD | `burned_native × 일별가격` 합계 | `EXP` (B) | `DL` `dailyHolderRevenue`, ultrasound.money(ETH) | **3소스 교차검증 대상.** 소각 재원이 수수료인지 트레저리인지 구분 |
| `burned_native` | 소각 토큰 수량 | token | 온체인 집계 | `EXP` (B) | `DUNE` | |
| `treasury_fee_usd` | 재단·DAO 트레저리 귀속 수수료 | USD | 체인별 배분규칙 적용 | `REF` + `EXP` (C) | 거버넌스 공시 | ⭐ **Arbitrum·OP의 시퀀서 수익이 여기 귀속된다. 매출이지만 포착액은 아니다** — Q4의 핵심 구분 |
| `staker_fee_share_usd` | **수수료 재원** 스테이커 귀속액 | USD | `(수수료배분총액) × (1 − 커미션율)` | `REF` + `EXP` (C) | 체인 문서 | ⚠️ **발행 재원 스테이킹 보상과 반드시 분리**(§10.3). 분리 불가 체인은 결측 처리 |

---

## 2. 토큰 인센티브와 순수익

| 변수 | 정의 | 단위 | 계산식 | 데이터 출처 | 대체 출처 | 주의사항 |
|---|---|---|---|---|---|---|
| `issuance_native` | 월간 신규 발행 토큰 수량(소각 차감 전) | token | 온체인 발행량, 또는 `Δtotal_supply + burned_native` 역산 | `EXP` (C) | 발행 스케줄 문서 | 역산 시 `total_supply` 정의 변경에 오염될 수 있음 |
| **`token_incentives_usd`** | **토큰 인센티브.** 검증자 보상·유동성 인센티브 등 **신규 발행 토큰**의 가치 | USD | `issuance_native × 월평균가격` | `EXP` + `DLC` (C) | `CG` 공급이력 | ⚠️ **월평균가격 사용**(기간 중 연속 배포이므로). 월말가 사용 금지 |
| `incentive_emission_usd` | 유동성·생태계 인센티브 배포액(발행 중 프로그램 배포분) | USD | — | — (**D**) | — | ❌ **체계적 확보 불가.** `token_incentives_usd` 전체 및 `net_supply_growth` 로 대체하고 이 사실을 보고서에 명시 |
| **`net_earnings_usd`** | **순수익(프로토콜 수준).** 프로토콜 매출에서 토큰 인센티브를 차감한 값 | USD | `protocol_revenue_usd − token_incentives_usd` | 파생 (C) | — | **음수 가능** — 대부분의 고인플레이션 체인에서 음수가 예상됨 |
| `nev_usd` | 순경제가치(보유자 수준) | USD | `holder_value_capture_usd − token_incentives_usd` | 파생 (C) | — | 트레저리 귀속분을 제외한 보수적 버전. `net_earnings_usd` 와 **함께 보고** |
| `net_earnings_margin` | 순수익률 | 비율 | `net_earnings_usd / user_fees_usd` | 파생 | — | 분모 0 근처에서 폭발 → winsorize |

> **`net_earnings_usd` 와 `nev_usd` 의 차이**: 전자는 트레저리 귀속분을 매출로 인정(프로토콜 관점), 후자는 제외(토큰 보유자 관점). 일반적으로 `net_earnings_usd ≥ nev_usd`. **Arbitrum·OP에서 두 값의 괴리가 가장 크게 나타날 것이며, 이 괴리 자체가 Q4의 서사다.**

---

## 3. 토큰 보유자의 가치 포착액

| 변수 | 정의 | 단위 | 계산식 | 데이터 출처 | 대체 출처 | 주의사항 |
|---|---|---|---|---|---|---|
| **`holder_value_capture_usd`** | **토큰 보유자의 가치 포착액.** 소각·바이백·스테이커 귀속 수익의 합 | USD | `burned_usd + buyback_usd + staker_fee_share_usd` | 파생 (B/C) | — | 본 연구의 핵심 파생변수 |
| `holder_value_capture_strict` | 엄격 정의(스테이킹 제외) | USD | `burned_usd + buyback_usd` | 파생 (B) | — | **강건성 R10 필수 병기**(§1.1) |
| `buyback_usd` | 프로토콜·재단의 토큰 바이백 집행액 | USD | 공시 기준 월 합계 | `REF` `buyback_events.csv` (**C/D**) | 거버넌스 포럼·공시 | ❌ 정형 소스 없음. 수작업 수집, 출처 URL 필수. **미확보를 0으로 처리 금지** — 결측 처리 |
| **`capture_ratio`** (κ) | 포착비율 | 비율 [0,1] | `holder_value_capture_usd / user_fees_usd` | 파생 (B) | — | ⭐ **Q4 핵심 조절변수.** **시변 변수로 구성**(Solana SIMD-96 반영, §8.9). 분모 하위 5% 구간은 불안정 → 플래그 |
| `capture_ratio_rev` | 매출 대비 포착비율 | 비율 | `holder_value_capture_usd / protocol_revenue_usd` | 파생 | — | 보조 지표 |

---

## 4. 토큰 시장·가치평가 변수

| 변수 | 정의 | 단위 | 계산식 | 데이터 출처 | 대체 출처 | 주의사항 |
|---|---|---|---|---|---|---|
| **`price_usd`** | 토큰 가격(월말 종가, UTC 00:00 일관 적용) | USD | 일별 종가의 월말값 | `DLC` `/chart/{coin}` — **무료·키 불필요·전 이력** (A) | `CG`, 거래소 klines, yfinance | Polygon은 MATIC/POL 접합 필요(§8.9) |
| **`ret_price_1m`** | **토큰 수익률(주 피설명변수)** | 로그수익률 | `ln(price_t / price_{t-1})` | 파생 (A) | — | ⚠️ **시총 수익률 사용 절대 금지**(§10.4). 코드에 assert 강제 |
| `ret_price_excess` | 시장 초과수익률 | 로그수익률 | `ret_price_1m − mkt_ret` | 파생 | — | 시간 FE 사양에서는 불필요(자동 흡수) |
| `circ_supply` | **유통량.** 시장에 유통 중인 토큰 수량 | token | 소스 제공값 또는 `mcap ÷ price` 역산 | `CG` (**C**) | `EXP`, 발행스케줄 재구성 | ⚠️ 소스별 정의 불일치·**소급 변경**. 정의 변경이 가짜 수익률을 만듦(§10.4) |
| `total_supply` | 총 공급량 | token | 온체인 `totalSupply` | `EXP` (B) | `CG` | |
| `max_supply` | 최대 공급량(없으면 NaN) | token | 상수 | `CG`, `REF` (A) | 백서 | ATOM·SOL 등 상한 없음 |
| **`mcap_usd`** | **토큰 시가총액** | USD | `price_usd × circ_supply` | `CG` `/coins/{id}/market_chart` (**C**) | 파생 계산 | ⚠️ **CoinGecko 무료 티어는 과거 365일 제한** — 본 프로젝트 최대 병목(`docs/03` §3.2 안 A/B/C) |
| **`fdv_usd`** | **완전희석가치** | USD | `price_usd × total_supply` | 파생 (B) | — | `max_supply` 아닌 `total_supply` 기준. 정의를 표에 명기. **단독 사용 금지, `mcap_usd` 와 병기** |
| `mcap_to_fdv` | 유통 비율 | 비율 | `mcap_usd / fdv_usd` | 파생 | — | 언락 압력 대용치. ARB·OP·SUI·APT에서 낮게 예상 |
| `volume_usd` | 월간 거래대금 | USD | 일별 합계 | `CG` (A) | 거래소 | |
| `turnover` | 회전율 | 비율 | `volume_usd / mcap_usd` | 파생 | — | 유동성 통제변수 |
| `vol_60d` | 60일 실현변동성(연율) | 비율 | `std(일별 ret) × √365` | 파생 (A) | — | |
| `net_supply_growth` | 유통량 증가율 | 로그증가율 | `ln(circ_supply_t / circ_supply_{t-1})` | 파생 (C) | — | ⭐ **Q6 주 변수.** 모든 발행·소각·언락의 **순효과 종합 대용치**. 정의 변경 점프 탐지 필요 |
| `inflation_rate_ann` | 연율 인플레이션 | 비율 | `net_supply_growth × 12` | 파생 | — | |

### 4.1 밸류에이션 배수·수익률 지표

| 변수 | 정의 | 단위 | 계산식 | 출처 | 주의사항 |
|---|---|---|---|---|---|
| `fee_yield` | 수수료 수익률 | 비율 | `TTM(user_fees_usd) / mcap_usd` | 파생 | TTM = 직전 12개월 합계. 12개월 미만은 결측 |
| **`rev_yield`** | **매출 수익률** | 비율 | `TTM(protocol_revenue_usd) / mcap_usd` | 파생 | ⭐ **Q3 주 예측변수** |
| `capture_yield` | 포착 수익률 | 비율 | `TTM(holder_value_capture_usd) / mcap_usd` | 파생 | Q4 예측 사양 |
| `earnings_yield` | 순수익 수익률 | 비율 | `TTM(net_earnings_usd) / mcap_usd` | 파생 | **음수 가능** → 로그 변환 불가, 수준 그대로 사용 |
| `ps_multiple` | 매출배수(P/S) | 배 | `mcap_usd / TTM(protocol_revenue_usd)` | 파생 | `1/rev_yield`. 분모 0 근처 폭발 → 서술 분석에만 사용 |
| `capture_per_token` | 토큰당 실질 포착액 | USD/token | `holder_value_capture_usd / circ_supply` | 파생 | ⭐ **Q6 사양 F4의 핵심** — 분자·분모를 한 변수에 결합 |

---

## 5. 네트워크 활동 지표 (통제변수)

| 변수 | 정의 | 단위 | 계산식 | 데이터 출처 | 대체 출처 | 주의사항 |
|---|---|---|---|---|---|---|
| `active_addresses` | 월간 활성 주소 수(고유) | 개 | 일별 고유주소의 **월간 재계산**(일별 합산 아님) | `GP`, `DUNE` (B) | `DL`, Artemis | ⚠️ **일별 활성주소를 월합산하면 중복 계상.** 반드시 월 단위 고유 카운트. 시빌·봇 오염 → 보조 통제변수로만 사용 |
| `tx_count` | 월간 거래 수 | 건 | 일별 합계 | `GP`, `DUNE` (B) | `EXP` | 체인별 트랜잭션 정의 상이(Solana 투표 트랜잭션 등) → **투표/시스템 트랜잭션 제외 여부 명시** |
| `tvl_usd` | 체인 DeFi TVL(월말) | USD | 월말 스냅샷 | `DL` `/v2/historicalChainTvl/{chain}` (A) | — | 이중계상(LST 등) 이슈. 수준보다 변화율 활용 권장 |
| `stablecoin_supply_usd` | 체인 내 스테이블코인 발행잔액(월말) | USD | 월말 스냅샷 | `DL` `/stablecoincharts/{chain}` (A) | — | ⭐ Tron 해석에 중요(USDT 전송이 매출 대부분) |
| `dex_volume_usd` | 월간 DEX 거래대금 | USD | 일별 합계 | `DL` `/overview/dexs/{chain}` (A) | — | |
| `avg_fee_per_tx` | 거래당 평균 수수료 | USD | `user_fees_usd / tx_count` | 파생 | — | 혼잡도 대용 |
| `chain_age_months` | 메인넷 출시 후 개월 | 개월 | `month_end − mainnet_launch_date` | `REF` (A) | — | |

---

## 6. 시장 통제변수

| 변수 | 정의 | 단위 | 계산식 | 데이터 출처 | 대체 출처 | 주의사항 |
|---|---|---|---|---|---|---|
| `btc_ret` | **BTC 수익률** | 로그수익률 | `ln(P^BTC_t / P^BTC_{t-1})` | `DLC` (A) | `CG`, 거래소 | |
| `eth_ret` | **ETH 수익률** | 로그수익률 | `ln(P^ETH_t / P^ETH_{t-1})` | `DLC` (A) | `CG` | ⚠️ **Ethereum이 표본에 포함되므로, ETH 관측치의 회귀에 `eth_ret` 를 통제변수로 넣으면 좌변=우변**. ETH 행에서는 제외하거나 시간 FE로 대체 |
| **`mkt_ret`** | **전체 가상자산 시장 수익률** | 로그수익률 | 시총가중: `ln(Σ_i mcap_{i,t} / Σ_i mcap_{i,t-1}·(1+r_i))` — 실무상 `Σ w_{i,t-1} · ret_i` (w=전월말 시총비중) | **자체 산출** (B) | `CG` `/global` 총시총 | ⚠️ 자체 산출 시 **표본 12개 체인만으로 구성하면 좌변과 순환**. 따라서 **표본 외 광범위 유니버스(상위 100종)로 별도 구성**하거나, `CG /global` 외생 지표 사용 |
| `mkt_ret_ex_own` | 자기 제외 시장수익률 | 로그수익률 | 체인 i 제외 시총가중 평균 | 파생 (B) | — | 순환 문제의 정공법. **주 사양에서 이것을 사용** |
| `rf` | 무위험수익률(1개월) | 비율 | 월율 환산 | `FRED` `DGS1MO` (A) | — | 초과수익률 산출용 |
| `regime` | 시장 체제 구분 | 범주 | `pre_1559 / bull21 / bear22 / post_merge / post_4844` | `REF` (A) | — | §8.9 사건일 기준 |

> ⚠️ **시간 고정효과(δ_t)를 포함하는 사양에서는 `btc_ret`·`eth_ret`·`mkt_ret` 가 완전 흡수되어 추정 불가**하다. 이들은 (a) 시간 FE 미사용 사양, (b) 베타 추정, (c) 포트폴리오 알파 산출에만 사용한다. 주 사양은 시간 FE를 쓰므로 시장변수를 별도 투입하지 않는다.

---

## 7. 분류 변수 (`data/raw/reference/chain_master.csv`, 수작업)

| 변수 | 값(통제 어휘) | 출처 | 주의사항 |
|---|---|---|---|
| `layer` | `L1` / `L2` | `REF` (B) | Polygon PoS는 사이드체인 — 분류 근거 명기 |
| `gas_token_is_native` | bool | `REF` (B) | ARB·OP는 FALSE(가스=ETH). **제외 기준 아님, 분류 변수**(§8.6) |
| `token_capture_type` | `burn` / `buyback` / `staking_fee_share` / `none` | `REF` (B) | 다중 시 주 유형 + 비중 기록 |
| `is_burn_dominant` | bool | `REF` (B) | `burned/holder_value_capture > 0.5` 로 **데이터 기반 재검증** |
| `is_net_inflationary` | bool | 파생 | **시변 변수로 구성**(체인 고정 아님) — `net_supply_growth > 0` |
| `fee_destination` | `burn`/`validator`/`treasury`/`sequencer_operator`/`mixed` | `REF` (B) | §9 표준화의 입력값 |
| `verified` / `source_url` / `verified_by` / `verified_date` | — | `REF` | **전 행 필수. 미검증 행은 주 표본 제외** |

---

## 8. 표본·품질 플래그

| 변수 | 정의 | 값 |
|---|---|---|
| `sample_flag` | 표본 구분 | `main` / `case_study`(Base) / `excluded` |
| `n_obs_chain` | 체인별 유효 관측 개월 | int — S2(≥24) 판정용 |
| `flag_suspicious_zero` | 결측 의심 0 구간 | bool (§10.2) |
| `flag_supply_jump` | 유통량 정의 변경 의심 | bool (§10.4) |
| `flag_source_divergence` | 소스 간 괴리 10% 초과 | bool (§9.4) |
| `flag_mechanism_change` | 당월 메커니즘 변경 발생 | bool (§8.9) |
| `flag_winsorized` | winsorize 적용 여부 | bool |

---

## 9. ⭐ 제공업체별 정의 차이와 표준화 방안

**본 절이 본 문서의 핵심이다.** 제공업체의 `fees`/`revenue` 필드는 **정의가 서로 다르므로 그대로 비교하면 안 된다.**

### 9.1 제공업체별 정의 대조 (🔎 문헌 기준, Phase 2.0에서 실측 검증)

| 개념 | DefiLlama | Token Terminal | growthepie | Artemis | **본 프로젝트** |
|---|---|---|---|---|---|
| 사용자가 낸 총액 | `fees` | `Fees` | `revenue`(체인 관점) | `fees` | **`user_fees_usd`** |
| 공급자 지급 | 명시 필드 없음 | `Supply-side fees` | `costs`(L1 DA) | 부분 | **`external_supplier_cost_usd`** |
| 프로토콜 귀속 | `revenue` | `Revenue` | `profit` | `revenue` | **`protocol_revenue_usd`** |
| 보유자 귀속 | `holdersRevenue` | — | — | — | **`holder_value_capture_usd`** |
| 인센티브 차감 후 | 없음 | `Earnings` | 없음 | 없음 | **`net_earnings_usd`** |

**확인된 불일치 지점**
1. **L2의 `revenue`**: DefiLlama 어댑터에 따라 L1 비용 **차감 전(gross)** 또는 **차감 후(net)** 가 혼재한다. growthepie의 `profit` 은 명시적으로 차감 후다. → **동일 열 이름이 다른 개념**.
2. **"보유자 매출"**: DefiLlama `holdersRevenue` 는 체인별로 소각만 잡기도, 스테이킹 분배까지 잡기도 한다.
3. **MEV·우선순위 수수료**: 포함 여부가 어댑터마다 다르다.
4. **트랜잭션 정의**: Solana의 투표 트랜잭션 포함 여부가 `tx_count` 와 `avg_fee_per_tx` 를 크게 바꾼다.
5. **Solana SIMD-96 반영 시점**: 어댑터가 우선순위 수수료 소각 종료를 언제 반영했는지 불명 → `protocol_revenue` 시계열에 인위적 단절 가능(§8.9).

### 9.2 표준화 원칙 — 5단계 프로토콜

> **원칙 0: 어떤 제공업체의 `revenue` 필드도 분석에 직접 투입하지 않는다.**
> 우리는 **검증 가능한 총액(`user_fees`)과 체인별 배분규칙으로 매출을 재구성**한다.

**1단계 — 원자 단위(atomic)만 외부에서 취득**
외부에서 받는 것은 정의 이견이 적은 두 가지로 한정한다: **① 총 사용자 수수료**, **② 온체인에서 직접 검증 가능한 소각량**. 나머지는 모두 자체 계산한다.

**2단계 — 체인별 배분규칙 테이블 구축** → `data/raw/reference/fee_split_rules.csv`
각 체인·기간에 대해 `user_fees` 를 다음 5개 성분으로 나누는 비율을 문헌·온체인 근거와 함께 기록한다.

| 열 | 내용 |
|---|---|
| `chain_id`, `valid_from`, `valid_to` | **기간별 행** — 메커니즘 변경 시 행 분리(예: Solana SIMD-96 전/후) |
| `share_burn`, `share_validator`, `share_treasury`, `share_staker`, `share_external_l1` | 합계 = 1.0 (검증 assert) |
| `commission_rate` | 검증자 커미션율 (`validator` ↔ `staker` 분리용) |
| `mev_included` | 해당 규칙의 `user_fees` 가 MEV를 포함하는지 |
| `source_url`, `verified_by`, `verified_date` | 근거 필수 |

**3단계 — 재구성 및 항등식 검증**
```
protocol_revenue_usd = user_fees_usd × (share_burn + share_treasury + share_staker)
external_supplier_cost_usd = user_fees_usd × (share_validator + share_external_l1)
assert |protocol_revenue + external_supplier_cost − user_fees| < 0.01 × user_fees
```
L2는 `share_external_l1` 을 비율이 아닌 **실측 `l1_data_cost_usd`** 로 대체한다(blob 가격 변동이 커서 고정비율이 부적절).

**4단계 — 우선순위 규칙 (소스 충돌 시)**
```
온체인 실측(EXP/DUNE)  >  growthepie(L2 전용)  >  DefiLlama  >  기타
```
`burned_usd` 는 반드시 온체인 실측을 채택한다. 제공업체 값은 **교차검증 용도로만** 사용한다.

**5단계 — 크로스워크 및 재현성 기록** → `data/processed/provider_crosswalk.csv`
사용한 모든 제공업체 필드에 대해 `(제공업체, 원본 필드명, 엔드포인트, 본 프로젝트 변수명, 변환식, 수집일)` 을 1행씩 기록한다. 보고서 부록에 수록하여 제3자가 동일 재구성을 할 수 있게 한다.

### 9.3 표준화 전후 비교 공시 (투명성)

`output/tables/T10_standardization_impact.csv` 에 체인별로 다음을 병기한다.

| 열 | 내용 |
|---|---|
| `dl_revenue_raw` | DefiLlama `revenue` 원본값 |
| `protocol_revenue_usd` | 본 프로젝트 재구성값 |
| `diff_pct` | 괴리율 |
| `diff_reason` | 괴리 원인(L1비용 차감 여부, MEV, 스테이킹 분배 등) |

**괴리가 큰 체인일수록 "제공업체 수치를 그대로 인용한 기존 리서치의 결론이 바뀔 수 있다"는 근거**가 되므로, 이 표는 보고서 본문에 배치한다.

### 9.4 교차검증 허용오차

| 변수 | 대조 소스 | 허용오차 | 초과 시 처리 |
|---|---|---|---|
| `user_fees_usd` | DL ↔ GP/DUNE | ±10% | `flag_source_divergence=TRUE`, 강건성에서 대체소스 사양 병기 |
| `burned_usd` | EXP ↔ DL | ±5% | 온체인 채택, 괴리 사유 기록 |
| `mcap_usd` | CG ↔ `price×circ_supply` | ±3% | 정의 차이 조사 후 기록 |
| `price_usd` | DLC ↔ CG | ±2% | 유동성 부족 의심, 플래그 |

---

## 10. 결측·이상치·정의 위반 방지 규칙

### 10.1 가격 순환성 (최우선)
`user_fees_usd = user_fees_native × price` 이고 `mcap = price × circ_supply` 이므로 양변에 `log(price)` 가 공유된다. **모든 주 사양은 `user_fees_native` 기준으로 재추정하여 R01에 병기**한다. 코드 가드: `assert_native_counterpart_exists()`.

### 10.2 결측을 0으로 처리 금지
어댑터 개시 이전 구간은 **`NaN`**. 30일 이상 연속 0은 `flag_suspicious_zero=TRUE`. `Δlog` 계산 시 0→양수 전이는 자동 제외하고 제외 건수를 `logs/data_quality_*.log` 에 기록.

### 10.3 발행 재원 vs 수수료 재원 분리
`staker_fee_share_usd`(수수료 재원, 매출)와 `token_incentives_usd`(발행 재원, 희석)를 혼동하면 Q4·Q6 결론이 역전된다. 분리 불가 체인은 `staker_fee_share_usd = NaN` 으로 두고, 해당 체인 제외 표본으로 강건성 확인.

### 10.4 수익률 정의 강제
`ln(mcap_t/mcap_{t-1}) = ret_price_1m + net_supply_growth` 이므로 시총 수익률을 피설명변수로 쓰면 공급 증가가 수익률에 (+)로 들어가 **Q6의 부호가 역전**된다. 코드 가드: `assert_price_return_only()`. `net_supply_growth` 가 단월 임계치 초과 시 `flag_supply_jump=TRUE`.

### 10.5 이상치
로그 변환 + **1/99% winsorize**(기본). 중위수 회귀·3개월 이동평균 매출 사양 병기. 상위 1% 이벤트는 표로 전량 공개.

### 10.6 TTM 변수
`TTM(x)` 는 직전 12개월 합계이며, **12개월 미만 이력은 결측**으로 둔다(부분 합산 금지). 이 규칙 때문에 Sui·Arbitrum의 수익률 예측 표본은 각각 1년씩 추가 축소된다.

---

## 11. 최종 분석 패널 스키마 요약

`data/processed/analysis_panel.parquet` — 키 `(chain_id, month_end)`

| 그룹 | 변수 수 | 대표 변수 |
|---|---|---|
| 식별자·플래그 | 9 | `chain_id`, `month_end`, `sample_flag`, `flag_*` |
| 수수료·매출 | 12 | `user_fees_usd`, `user_fees_native`, `protocol_revenue_usd`, `burned_usd`, `treasury_fee_usd`, `staker_fee_share_usd` |
| 인센티브·순수익 | 6 | `token_incentives_usd`, `net_earnings_usd`, `nev_usd` |
| 포착 | 5 | `holder_value_capture_usd`, `capture_ratio`, `capture_per_token` |
| 시장·가치평가 | 16 | `price_usd`, `ret_price_1m`, `mcap_usd`, `fdv_usd`, `circ_supply`, `net_supply_growth`, `rev_yield` |
| 활동 | 7 | `tvl_usd`, `stablecoin_supply_usd`, `active_addresses`, `tx_count` |
| 시장 통제 | 6 | `btc_ret`, `eth_ret`, `mkt_ret_ex_own`, `rf`, `regime` |
| 분류 | 8 | `layer`, `gas_token_is_native`, `token_capture_type` |
| **합계** | **~69** | |

동반 산출: `analysis_panel.schema.json`(열별 dtype·정의·결측률·출처), `provider_crosswalk.csv`

---

## 개정 이력

| 일자 | 내용 |
|---|---|
| 2026-08-31 | 최초 작성. 사용자 개념 정의 반영, 수수료/매출 폭포 확정, 검증자 커미션↔스테이커 귀속 분리(§1.1), 제공업체 표준화 5단계 프로토콜(§9). `docs/02_variables.md` 를 대체. |
