# 04. 데이터 확보 가능성 (Data Availability Assessment)

**작성일**: 2026-08-31
**검증 방법**: 본 실행 환경에서 직접 네트워크 호출 및 패키지 설치 실측

---

## 4.1 실행 환경 실측 결과 — ⚠️ 최우선 제약

본 세션은 이그레스 프록시(egress proxy) 정책이 적용된 원격 컨테이너다. **분석에 필요한 데이터 API 도메인이 현재 차단되어 있음을 실측으로 확인했다.**

| 대상 | 방법 | 결과 | 판정 |
|---|---|---|---|
| `api.llama.fi:443` | `curl` (프록시 경유) | `curl rc=56`, 게이트웨이 **403 CONNECT (policy denial)** | ❌ **차단** |
| `api.coingecko.com:443` | `curl` (프록시 경유) | 게이트웨이 **403 CONNECT (policy denial)** | ❌ **차단** |
| `api.llama.fi` | `WebFetch` 도구 | `EGRESS_BLOCKED` | ❌ **차단** |
| `api.coingecko.com` | `WebFetch` 도구 | `EGRESS_BLOCKED` | ❌ **차단** |
| `raw.githubusercontent.com` | `WebFetch` 도구 | HTTP 404 (서버 도달 성공) | ✅ **도달 가능** |
| `pypi.org` / `files.pythonhosted.org` | `pip install` | 성공 | ✅ **도달 가능** (프록시 예외 목록에 포함) |
| 웹 검색 | `WebSearch` 도구 | 정상 | ✅ **가능** (문서 조사용) |

프록시 상태 조회(`$HTTPS_PROXY/__agentproxy/status`)의 `recentRelayFailures` 에 위 403 기록이 그대로 남아 있으며, `noProxy` 허용 목록에는 패키지 저장소(pypi, npm, crates, go proxy)만 포함되어 있고 데이터 API 도메인은 없다.

### 결론과 필요한 조치

> **본 환경에서는 실제 데이터 수집을 실행할 수 없다.** 파이프라인 코드 작성·단위 테스트·계량모형 검증까지는 가능하나, 수집(Phase 2)은 아래 중 하나가 선행되어야 한다.

**옵션 1 (권장) — 환경 이그레스 허용목록 확장**
아래 도메인을 원격 환경 네트워크 정책에 추가 요청:
```
api.llama.fi
coins.llama.fi
stablecoins.llama.fi
api.growthepie.xyz
api.coingecko.com
api.dune.com
api.etherscan.io
api.stlouisfed.org
api.artemisxyz.com
```
**옵션 2 — 로컬/사내 환경에서 수집 실행**
본 저장소를 클론하여 네트워크 제약이 없는 환경에서 `src/collect_*.py` 실행 → `data/raw/` 산출물을 저장소에 커밋(용량이 크면 별도 저장소/스토리지). 이후 분석은 어느 환경에서나 재현 가능.

**옵션 3 — 오프라인 개발 병행 (즉시 착수 가능)**
`--offline` 모드와 합성 데이터 생성기(`src/make_synthetic_panel.py`)로 패널 구축·회귀·표/차트 파이프라인을 **끝까지 완주 검증**한 뒤, 데이터가 확보되는 즉시 동일 코드로 실데이터를 흘려보낸다. **이 방식을 기본 작업 계획으로 채택한다.**

### 분석 스택은 확보됨 (실측)
```
Python 3.11.15
pandas 3.0.5 | numpy 2.4.6 | statsmodels 0.15.0 | linearmodels 7.0 | matplotlib 3.11.1 | pyarrow 25.0.1
```
패널 고정효과(`linearmodels.PanelOLS`), Driscoll-Kraay/클러스터 표준오차, Fama-MacBeth(`linearmodels.FamaMacBeth`) 모두 사용 가능하다.

---

## 4.2 변수별 확보 가능성 평가

네트워크 제약이 해소된 것을 전제로 한, 변수 자체의 확보 난이도 평가.

| 변수군 | 대표 변수 | 등급 | 무료 확보 | 주요 애로 | 대응 |
|---|---|---|---|---|---|
| 매출(USD) | `fees_gross_usd` | **A** | ✅ DefiLlama | 정의 이질성 | 어댑터 감사 |
| **매출(네이티브)** | `fees_gross_native` | **B** | △ | USD만 제공하는 소스 많음 | `USD ÷ 일별가격` 역산 (근사, 명시) |
| L2 DA 비용 | `l1_data_cost_usd` | **B** | ✅ growthepie | 주요 L2만 커버 | 미커버 L2는 결측 처리 |
| 소각 | `burn_usd` | **B** | ✅ 익스플로러/DefiLlama | 체인별 산발 | 3소스 교차검증 |
| **바이백** | `buyback_usd` | **C/D** | ✗ | 정형 소스 부재 | 수작업 CSV + 미확보 명시 |
| **수수료재원 스테이킹** | `staking_reward_from_fees_usd` | **C** | △ | 발행재원과 혼재 | 분리 불가 체인은 결측 |
| 가격 | `price_usd` | **A** | ✅ DefiLlama Coins (전 이력, 키 불필요) | — | — |
| **시가총액 장기이력** | `mcap_circ_usd` | **C** | ✗ **(최대 병목)** | CoinGecko 무료 = **과거 365일 제한** | `docs/03_data_sources.md` §3.2 안 A/B/C |
| 유통공급 이력 | `circ_supply` | **C** | △ | 소스별 정의 상이 | 온체인 재구성 + 정의 문서화 |
| **인센티브 배포** | `incentive_emission_usd` | **D** | ✗ | 체계적 소스 부재 | **`net_supply_growth` 대용** (명시) |
| TVL·스테이블·DEX | `tvl_usd` 등 | **A** | ✅ DefiLlama | — | — |
| 활성주소·트랜잭션 | `active_addresses` | **B** | ✅ growthepie/Dune | 시빌·정의 상이 | 보조 통제변수로만 |
| 분류(L1/L2, 포착유형) | `token_capture_type` | **B** | 수작업 | 판정 주관성 | 근거 URL·검증자 기록, 2인 교차검증 |

---

## 4.3 확보 실패 시 연구 질문별 영향도

| 질문 | 필수 변수 | 실패 시나리오 | 영향 | 대체 계획 |
|---|---|---|---|---|
| Q1 | `mcap`, `fees` | 시총 장기이력 미확보 | **치명** | 표본기간을 최근 365일로 축소(T≈12) → 패널 회귀 사실상 불가. **유료 전환(안 A) 강력 권고** |
| Q2 | `price`, `fees` | — | 낮음 | 가격은 무료 전 이력 확보 가능. **Q2는 시총 없이도 수행 가능** |
| Q3 | `rev_yield` = fees/mcap | 시총 미확보 | **높음** | 분모를 시총 대신 **가격×총공급(FDV)** 로 대체 가능(품질 손실 명시) |
| Q4 | `κ` (TAR/GFR) | 바이백·스테이킹 분해 실패 | 중간 | κ를 **소각만으로 구성한 축소판**(`burn/fees`)으로 대체하고, 분류더미(`token_capture_type`) 기반 이산 분석 병행 |
| Q5 | 분류 변수 | — | 낮음 | 수작업으로 확보 가능 |
| Q6 | `net_supply_growth` | 유통공급 이력 미확보 | **높음** | `total_supply` 증가율로 대체(언락 반영 못함, 명시). 최후엔 **연간 발행률 상수** 근사 → 시계열 분석 불가, 횡단면만 |

> **핵심 판단**: Q2와 Q5는 무료 데이터만으로 완주 가능하다. **Q1·Q3·Q6은 시가총액/유통공급 장기 이력에 의존**하며, 이것이 본 프로젝트의 유일한 실질적 예산 결정 지점이다(월 $35 수준). 무료로 강행할 경우의 품질 저하를 보고서에 반드시 명기한다.

---

## 4.4 표본 크기의 현실적 기대치

| 항목 | 낙관 | 기준 | 비관 |
|---|---|---|---|
| 체인 수 N | 40 | 28 | 15 |
| 기간 T (월) | 66 (2021-01~) | 42 (2023-01~) | 12 (365일 제한 시) |
| 유효 관측 수 (불균형) | ~2,000 | ~1,000 | ~180 |
| 클러스터 수 (체인) | 40 | 28 | 15 |

**클러스터 수 15~40은 클러스터 강건 표준오차의 점근이론이 잘 작동하지 않는 구간**이다. 따라서 wild cluster bootstrap을 기본 병기하고(§01 §1.6), 모형 모수 개수를 엄격히 제한한다. 비관 시나리오(T=12)에서는 패널 회귀 대신 **횡단면 회귀 + 포트폴리오 소트** 중심으로 설계를 축소한다.

---

## 4.5 데이터 확보 체크리스트 (Phase 2 착수 조건)

- [ ] 이그레스 허용목록 확장 또는 대체 실행 환경 확보 (§4.1)
- [ ] `src/verify_sources.py` 실행 완료 → 소스별 실제 스키마·최장 이력·rate limit 기록
- [ ] 시가총액 장기 이력 확보 방안 확정 (안 A/B/C 중 택1) 및 승인
- [ ] `chain_master.csv` 초안 작성 및 2인 교차검증 완료
- [ ] DefiLlama 어댑터 감사(`docs/adapter_audit.md`) 대상 체인 전수 완료
- [ ] 오프라인 합성 데이터로 파이프라인 end-to-end 완주 확인
