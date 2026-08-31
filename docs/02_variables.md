# 02. 필요한 변수 및 데이터 정의서 (설계 초안 — 대체됨)

> ⚠️ **본 문서는 Phase 0 설계 초안이며, [`docs/variable_dictionary.md`](variable_dictionary.md) 로 대체되었다.**
> 변수 정의가 충돌할 경우 `variable_dictionary.md` 를 따른다. 본 문서는 설계 경위 기록용으로만 보존한다.
>
> 주요 변경: 사용자 개념 정의(사용자 수수료/프로토콜 매출/토큰 인센티브/순수익/가치 포착액) 반영,
> 검증자 커미션과 스테이커 귀속분 분리, 제공업체 정의 표준화 프로토콜 추가.

**작성일**: 2026-08-31
**원칙**: 모든 변수는 (정의식, 단위, 빈도, 원본 소스, 수집일, 확보난이도) 를 반드시 기록한다.

**확보난이도 등급**
| 등급 | 의미 |
|---|---|
| **A** | 무료 API로 직접 획득 가능 |
| **B** | 무료지만 가공·다중소스 결합·수작업 검증 필요 |
| **C** | 유료 소스가 표준이며, 무료 대체는 커버리지/품질 손실 수반 |
| **D** | 체계적 확보가 사실상 불가 → 대용치(proxy) 사용 또는 분석에서 제외 |

---

## 2.0 패널 식별자

| 변수 | 정의 | 단위 | 등급 |
|---|---|---|---|
| `chain_id` | 자체 표준 키 (예: `ethereum`, `arbitrum`, `solana`) | str | A |
| `date` | 관측 월말 (UTC, `YYYY-MM-31` 형식의 월말일) | date | A |
| `obs_start` / `obs_end` | 체인별 유효 관측 구간 | date | B |

---

## 2.1 매출 블록 (Revenue Block) — 핵심 설명변수

| 변수 | 정의식 | 단위 | 빈도 | 등급 | 비고 |
|---|---|---|---|---|---|
| `fees_gross_usd` | 사용자가 지불한 전체 수수료 (GFR) | USD | 일→월합 | A | MEV 팁 포함 여부를 체인별로 명시 |
| `fees_gross_native` | 동일 항목의 **네이티브 토큰 단위** | token | 일→월합 | **B** | ⚠️ **필수**. 가격 순환성 문제(§5.3) 진단의 유일한 수단 |
| `l1_data_cost_usd` | L2가 L1에 지불한 DA/calldata/blob/증명 비용 | USD | 일→월합 | B | L2 전용. EIP-4844(2024-03) 전후 구조적 단절 |
| `fees_net_usd` | `fees_gross_usd − l1_data_cost_usd` (NFR) | USD | 월 | B | L1은 `= fees_gross_usd` |
| `burn_usd` | 수수료 재원으로 소각된 토큰의 USD 가치 | USD | 일→월합 | B | ETH: EIP-1559 base fee. 소각 유무는 체인별 검증 |
| `burn_native` | 소각 토큰 수량 | token | 일→월합 | B | |
| `buyback_usd` | 프로토콜/재단의 토큰 바이백 집행액 | USD | 월 | **C/D** | 공시가 산발적. 수작업 수집 + 미확보 시 결측 처리 |
| `staking_reward_from_fees_usd` | **수수료 재원** 스테이킹 분배액 | USD | 월 | **C** | ⚠️ 발행 재원 보상과 반드시 분리 |
| `treasury_revenue_usd` | 트레저리/재단 귀속 수수료 | USD | 월 | C | 토큰 보유자 귀속 아님 → TAR에서 제외 |
| `tar_usd` | **`burn_usd + buyback_usd + staking_reward_from_fees_usd`** (TAR) | USD | 월 | B | **파생변수. 본 연구의 핵심** |
| `capture_ratio` (κ) | `tar_usd / fees_gross_usd`, [0,1]로 클립 | 비율 | 월 | B | Q4의 조절변수 |

---

## 2.2 토큰·시장 블록 (Market Block) — 핵심 피설명변수

| 변수 | 정의식 | 단위 | 빈도 | 등급 | 비고 |
|---|---|---|---|---|---|
| `price_usd` | 월말 종가 (UTC 00:00 기준 일관 적용) | USD | 일→월말 | A | |
| `mcap_circ_usd` | 유통 시가총액 = `price × circ_supply` | USD | 월말 | **C** | ⚠️ **장기 이력이 최대 제약** (§04 참조) |
| `mcap_fdv_usd` | 완전희석 시총 = `price × total_supply` | USD | 월말 | B | 병행 보고. 단독 사용 금지 |
| `ret_price_1m` | `log(price_t / price_{t-1})` | 로그수익률 | 월 | A | **주 피설명변수** |
| `ret_mcap_1m` | `log(mcap_t / mcap_{t-1})` | 로그수익률 | 월 | C | ⚠️ 주 분석에 사용 금지 (§5.16) — 진단용만 |
| `volume_usd` | 월간 거래대금 | USD | 일→월합 | A | |
| `turnover` | `volume_usd / mcap_circ_usd` | 비율 | 월 | C | 유동성 통제변수 |
| `vol_60d` | 일간 수익률 60일 표준편차(연율화) | 비율 | 월말 | A | |
| `rev_yield` | **`fees_gross_usd(TTM) / mcap_circ_usd`** | 비율 | 월말 | B | **Q3 주 예측변수** ("매출수익률") |
| `tar_yield` | `tar_usd(TTM) / mcap_circ_usd` | 비율 | 월말 | B | 포착 반영 버전 |
| `ps_multiple` | `mcap_circ_usd / fees_gross_usd(TTM)` | 배 | 월말 | B | 서술 분석용 (`1/rev_yield`) |

---

## 2.3 공급·발행 블록 (Supply & Emission Block) — Q6 핵심

| 변수 | 정의식 | 단위 | 빈도 | 등급 | 비고 |
|---|---|---|---|---|---|
| `circ_supply` | 유통 공급량 | token | 월말 | **C** | 소스별 정의 불일치 (§5.9) |
| `total_supply` | 총 공급량 | token | 월말 | B | |
| `max_supply` | 최대 공급량 (없으면 NaN) | token | 상수 | A | |
| `gross_issuance_native` | 월간 신규 발행량 (소각 차감 전) | token | 월 | **C** | 온체인 직접 산출 or `Δtotal_supply + burn` 로 역산 |
| `gross_issuance_usd` | `gross_issuance_native × 월평균가격` | USD | 월 | C | 평균가 사용(월말가 아님) — 기간 중 배포이므로 |
| `net_supply_growth` | `log(circ_supply_t / circ_supply_{t-1})` | 로그증가율 | 월 | C | **Q6 주 변수.** 모든 발행·소각·언락을 종합 포착하는 **대용치** |
| `incentive_emission_usd` | 유동성/생태계 인센티브 배포액 | USD | 월 | **D** | ⚠️ 체계적 확보 불가 → `net_supply_growth`로 대체하고 이를 명시 |
| `inflation_rate` | `net_supply_growth × 12` (연율) | 비율 | 월 | C | |
| `nev_usd` | **`tar_usd − gross_issuance_usd`** (NEV) | USD | 월 | C | **Q6 핵심 파생변수.** 음수 가능 |
| `nev_yield` | `nev_usd / mcap_circ_usd_{t-1}` | 비율 | 월 | C | 사양 F2 |
| `tar_per_token` | `tar_usd / circ_supply` | USD/token | 월 | C | 사양 F4의 분자 |
| `staking_ratio` | 스테이킹된 공급 / 유통 공급 | 비율 | 월말 | C | |

> ⚠️ **`incentive_emission_usd`(등급 D) 처리 방침**: 체인별·프로그램별 인센티브 배포액을 일관된 정의로 전 표본에 확보하는 것은 현실적으로 불가능하다. 따라서 Q6은 **`net_supply_growth`(유통 공급 증가율)** 를 "모든 발행·인센티브·언락의 순효과"를 포착하는 종합 대용치로 사용한다. 이 선택의 한계 — 유통량 정의 변경에 따른 인위적 점프(§5.9) — 를 보고서에 명시하고, `total_supply` 기준 증가율로 강건성을 확인한다.

---

## 2.4 활동·펀더멘털 통제 블록 (Activity Controls)

| 변수 | 정의 | 단위 | 등급 | 비고 |
|---|---|---|---|---|
| `tvl_usd` | 체인 DeFi TVL (월말) | USD | A | |
| `stablecoin_supply_usd` | 체인 내 스테이블코인 발행잔액 | USD | A | 결제·정산 활동 대용 |
| `dex_volume_usd` | 월간 DEX 거래대금 | USD | A | |
| `active_addresses` | 월간 활성 주소 수 | 개 | B | 시빌 오염 주의 |
| `tx_count` | 월간 트랜잭션 수 | 건 | B | |
| `avg_fee_per_tx` | `fees_gross_usd / tx_count` | USD | B | 혼잡도 대용 |
| `bridged_tvl_usd` | L2 브릿지 예치액 | USD | B | L2 전용 |
| `chain_age_months` | 메인넷 출시 후 개월 수 | 개월 | A | |

---

## 2.5 분류 블록 (Classification) — 수작업 코딩, `chain_master.csv`

| 변수 | 값 (통제 어휘) | 등급 | 비고 |
|---|---|---|---|
| `layer` | `L1` / `L2` / `L3` / `appchain` | B | Q5 |
| `l2_type` | `optimistic` / `zk` / `validium` / `NA` | B | |
| `vm` | `EVM` / `SVM` / `MoveVM` / `CosmWasm` / `other` | B | |
| `consensus` | `PoS` / `PoW` / `PoA` / `centralized_sequencer` | B | |
| `fee_destination` | `burn` / `validator` / `treasury` / `sequencer_operator` / `mixed` | **B** | 다중 시 비중 기록 |
| `token_capture_type` | `burn` / `buyback` / `staking_fee_share` / `none` | **B** | Q4·Q5 핵심 |
| `is_burn_dominant` | bool (`burn` 비중 > 50%) | B | Q5 |
| `is_net_inflationary` | bool (표본 기간 평균 `net_supply_growth` > 0) | B | Q5. **시변 변수로도 별도 구성** |
| `gas_token_is_native` | bool | B | false면 주 표본에서 제외 |
| `mainnet_launch_date` | date | A | |
| `token_launch_date` | date | A | |
| `mechanism_change_dates` | 수수료/발행 메커니즘 변경일 목록 | **B** | 예: EIP-1559, Merge, EIP-4844. §5.17 |
| `source_url` / `verified_by` / `verified_date` | 근거 URL, 검증자, 검증일 | — | **모든 행 필수 기입** |

---

## 2.6 시장요인 (Factor Block)

| 변수 | 정의 | 등급 | 비고 |
|---|---|---|---|
| `mkt_ret` | 시총가중 암호자산 시장 로그수익률 | B | 시간 FE 사용 시 자동 흡수. 미사용 사양에 필요 |
| `btc_ret`, `eth_ret` | BTC/ETH 월간 로그수익률 | A | |
| `rf` | 1개월 미국채 수익률 | A | FRED (`DGS1MO`). 초과수익률 산출용 |
| `regime` | `pre-1559` / `bull21` / `bear22` / `post-merge` / `post-4844` 등 | B | §5.17 |

---

## 2.7 변수 산출 순서 (파생 의존관계)

```
raw 수집
  ├─ fees_gross_usd, fees_gross_native, l1_data_cost_usd, burn_*
  ├─ price_usd, circ_supply, total_supply, volume_usd
  └─ tvl_usd, tx_count, active_addresses, stablecoin_supply_usd
        │
        ▼  (build_panel.py: 월간 정렬·집계)
  fees_net_usd = fees_gross_usd − l1_data_cost_usd
  mcap_circ_usd = price_usd × circ_supply
  ret_price_1m  = Δlog(price_usd)
  net_supply_growth = Δlog(circ_supply)
        │
        ▼  (features.py: 연구 개념 변수)
  tar_usd       = burn_usd + buyback_usd + staking_reward_from_fees_usd
  capture_ratio = tar_usd / fees_gross_usd
  gross_issuance_usd = (Δtotal_supply + burn_native) × avg_price
  nev_usd       = tar_usd − gross_issuance_usd
  rev_yield     = TTM(fees_gross_usd) / mcap_circ_usd
  tar_per_token = tar_usd / circ_supply
        │
        ▼  (winsorize, 결측 규칙, 최소관측 필터)
  analysis_panel.parquet
```

---

## 2.8 기록 의무 (Provenance)

모든 raw 파일은 동일 디렉터리에 `<파일명>.meta.json` 을 동반하며, 다음을 포함한다.

```json
{
  "source_name": "DefiLlama Fees & Revenue",
  "endpoint": "https://api.llama.fi/summary/fees/ethereum?dataType=dailyFees",
  "collected_at_utc": "2026-09-01T03:12:44Z",
  "http_status": 200,
  "row_count": 1893,
  "date_range": ["2021-01-01", "2026-06-30"],
  "sha256": "…",
  "collector_version": "src/collect_defillama.py@<git-sha>",
  "license_note": "…",
  "known_caveats": ["어댑터 소급 수정 가능", "2021-08 이전 결측"]
}
```
