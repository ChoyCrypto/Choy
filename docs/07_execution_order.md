# 07. 실행 순서 (Execution Plan)

**작성일**: 2026-08-31
**표기**: 🚦 = 다음 단계 진입 전 반드시 통과해야 하는 게이트

---

## Phase 0 — 환경 및 설계 확정 ✅ (본 커밋에서 완료)

| # | 작업 | 산출물 | 상태 |
|---|---|---|---|
| 0.1 | 폴더 구조 생성 | 디렉터리 트리 | ✅ |
| 0.2 | 연구 설계·가설·계량모형 확정 | `docs/01_research_design.md` | ✅ |
| 0.3 | 변수 정의서 | `docs/02_variables.md` | ✅ |
| 0.4 | 데이터 출처 목록 | `docs/03_data_sources.md` | ✅ |
| 0.5 | 확보 가능성 실측 | `docs/04_data_availability.md` | ✅ |
| 0.6 | 함정·대응 목록 | `docs/05_analysis_pitfalls.md` | ✅ |
| 0.7 | 분석 스택 설치 검증 | pandas/statsmodels/linearmodels 확인 | ✅ |

🚦 **게이트 G0**: 설계 승인. **결과를 본 뒤 주 사양을 변경하지 않기 위해, 이 시점의 커밋이 사전등록(pre-registration) 증거가 된다.**

---

## Phase 1 — 유니버스 및 기준정보 (수집 전 필수)

| # | 작업 | 스크립트/산출물 | 비고 |
|---|---|---|---|
| 1.1 | 체인 후보 목록 초안 | `data/raw/reference/chain_master.csv` | 소스별 ID 매핑 포함 |
| 1.2 | 분류 수작업 코딩 | 동 파일 | `token_capture_type`, `fee_destination` 등. **행마다 근거 URL 필수** |
| 1.3 | 2인 교차검증 | `verified_by`, `verified_date` 기입 | 판정 불일치는 별도 기록 |
| 1.4 | 메커니즘 변경 이벤트 정리 | `mechanism_changes.csv` | EIP-1559, Merge, EIP-4844 등 |
| 1.5 | 바이백 공시 수집 | `buyback_events.csv` | 확보 실패 시 결측 명시 |

🚦 **게이트 G1**: `chain_master.csv` 의 모든 행이 검증 완료. 미검증 행은 주 표본에서 제외.

---

## Phase 2 — 데이터 수집 (⚠️ 네트워크 제약 해소 필요)

> 선행 조건: `docs/04_data_availability.md` §4.1 의 옵션 1 또는 2. 미해소 시 **Phase 2를 건너뛰고 Phase 3'(합성 데이터)로 우회**하여 파이프라인을 먼저 완성한다.

| # | 작업 | 스크립트 | 산출물 |
|---|---|---|---|
| 2.0 | **소스 실측 검증** | `verify_sources.py` | `logs/source_verification_*.json`, `docs/03` 갱신 |
| 2.1 | 수수료·매출·TVL·스테이블·DEX | `collect_defillama.py` | `data/raw/defillama/` |
| 2.2 | 가격 (전 이력) | `collect_prices.py` | `data/raw/*/` |
| 2.3 | 시총·공급량 | `collect_marketcap.py` | 안 A/B/C 분기 |
| 2.4 | L2 DA 비용·활동지표 | `collect_growthepie.py` | `data/raw/growthepie/` |
| 2.5 | 소각·온체인 공급 (교차검증용) | `collect_explorer.py` | `data/raw/explorer/` |
| 2.6 | 무위험수익률 | `collect_macro.py` | `data/raw/fred/` |
| 2.7 | 스냅샷 아카이브 개시 | `snapshot_archive.py` | 이후 **매월 정기 실행** |

🚦 **게이트 G2**: 모든 raw 파일에 `.meta.json` 존재. `logs/errors_*.log` 의 미해결 실패 0건.

---

## Phase 2' — 어댑터 정의 감사 (Phase 2와 병행)

| # | 작업 | 산출물 |
|---|---|---|
| 2'.1 | DefiLlama fee 어댑터 소스코드 전수 확인 | `docs/adapter_audit.md` |
| 2'.2 | 체인별 (포함/제외 항목, 개시일, 정의 변경) 기록 | 동 문서 |

🚦 **게이트 G2'**: 감사되지 않은 체인의 매출 데이터는 사용하지 않는다 (§05 5.8).

---

## Phase 3 — 검증 및 패널 구축

| # | 작업 | 스크립트 | 산출물 |
|---|---|---|---|
| 3.1 | point-in-time 유니버스 확정 | `build_universe.py` | 시점별 편입 목록 |
| 3.2 | 원본 품질검사 (결측·의심 0·절단) | `validate_raw.py` | `logs/data_quality_*.log`, 커버리지 매트릭스 |
| 3.3 | 소스 간 교차검증 | `reconcile_sources.py` | `output/tables/source_reconciliation.csv` |
| 3.4 | 일간→월간 패널 구축 | `build_panel.py` | `data/processed/monthly_panel.parquet` |
| 3.5 | 연구개념 파생변수 (TAR, NEV, κ, rev_yield) | `features.py` | `data/processed/analysis_panel.parquet` + schema |

🚦 **게이트 G3**: 커버리지 매트릭스에서 주 변수 결측률 확인 → §04 §4.3의 "실패 시나리오" 해당 여부 판정 및 **연구 질문 범위 조정 결정**.

---

## Phase 3' — 오프라인 우회 (네트워크 미해소 시 즉시 착수)

| # | 작업 | 스크립트 |
|---|---|---|
| 3'.1 | 알려진 계수를 심어 넣은 합성 패널 생성 | `make_synthetic_panel.py` |
| 3'.2 | Phase 4~6 전 과정을 합성 데이터로 완주 | 동일 스크립트군 |
| 3'.3 | **추정기가 심어둔 참값을 회수하는지 검증** | 회귀 코드의 정합성 증명 |

이 단계는 실데이터 확보 여부와 무관하게 **분석 코드의 정확성을 보증**하므로, 순서상 항상 수행한다.

---

## Phase 4 — 기술통계 및 탐색

| # | 작업 | 산출물 |
|---|---|---|
| 4.1 | 표본 기술통계·커버리지 | `T01_descriptive.csv` |
| 4.2 | P/S 배수 분포·지속성 | `F03_ps_multiple_timeseries` |
| 4.3 | 매출 vs 시총 산점도 (로그) | `F01_revenue_vs_mcap` |
| 4.4 | 매출증가율 vs 공급증가율 사분면 | `F05_growth_quadrant` |
| 4.5 | 단위근·횡단면상관 사전 진단 | `R05`, `R06` |

🚦 **게이트 G4**: 정상성 진단 결과에 따라 **주 사양을 수준/차분 중 확정** (설계서 §1.6 규칙에 따름 — 사후 재량 아님).

---

## Phase 5 — 주 분석 (Q1~Q6)

| 순서 | 질문 | 스크립트 | 표 |
|---|---|---|---|
| 5.1 | Q1 수준회귀 | `analysis_q1_level.py` | T02 |
| 5.2 | Q2 동시점 수익률 | `analysis_q2_contemp.py` | T03 |
| 5.3 | Q3 예측회귀 + FM | `analysis_q3_predict.py` | T04 |
| 5.4 | Q3 포트폴리오 소트 | `analysis_q3_portfolio.py` | T05, F04 |
| 5.5 | Q4 포착 교차항 | `analysis_q4_capture.py` | T06 |
| 5.6 | Q5 그룹 이질성 | `analysis_q5_hetero.py` | T07 |
| 5.7 | Q6 발행 상쇄 | `analysis_q6_emission.py` | T08 |

**실행 원칙**: 5.1~5.7을 **한 번에 일괄 실행**하고 결과를 확정한 뒤 해석에 들어간다. 개별 결과를 보고 사양을 조정하지 않는다(§05 5.13).

---

## Phase 6 — 강건성

| # | 작업 | 산출물 |
|---|---|---|
| 6.1 | R1~R10 일괄 실행 | `analysis_robustness.py` → `R01`~`R10` |
| 6.2 | 역인과·그랜저 | `analysis_causality.py` → `R03` |
| 6.3 | 다중검정 보정 | `T09` 에 통합 |

🚦 **게이트 G6**: **R1(네이티브 단위 매출)에서 주 결과가 소멸하면**, 해당 결론은 "가격 순환성에 의한 항등식"으로 재해석하여 보고서 서술을 수정한다. 이는 사양 변경이 아니라 **사전에 정한 해석 규칙**이다.

---

## Phase 7 — 산출물 생성 및 보고서

| # | 작업 | 산출물 |
|---|---|---|
| 7.1 | 표 일괄 생성 (CSV + MD) | `make_tables.py` → `output/tables/` |
| 7.2 | 차트 일괄 생성 | `make_charts.py` → `output/charts/` |
| 7.3 | 보고서 초안 | `output/report/report_draft.md` |
| 7.4 | 기관투자자용 요약 1p | `output/report/executive_summary.md` |
| 7.5 | 최종 방법론 문서 확정 | `docs/methodology.md` |

---

## Phase 8 — 재현성 검증 (최종 게이트)

| # | 작업 | 판정 기준 |
|---|---|---|
| 8.1 | `data/processed`, `output` 전체 삭제 후 `python -m src.run_all` | 무오류 완주 |
| 8.2 | 산출물 해시 대조 | 이전 실행과 동일 |
| 8.3 | 로그 검토 | 미해결 오류 0건, 모든 결측이 문서화된 사유를 가짐 |
| 8.4 | 문서-코드 정합 | `docs/02` 의 모든 변수가 `analysis_panel.schema.json` 에 존재 |

🚦 **게이트 G8**: 통과 시 보고서 확정.

---

## 실행 명령 요약

```bash
make verify        # Phase 2.0  소스 실측 검증
make collect       # Phase 2    수집 (네트워크 필요)
make synthetic     # Phase 3'   합성 데이터 (오프라인 검증)
make validate      # Phase 3.2~3.3
make panel         # Phase 3.4~3.5
make analyze       # Phase 4~6
make report        # Phase 7
make all           # 전체
make reproduce     # Phase 8 재현성 검증
```

---

## 즉시 착수 가능 여부 요약

| Phase | 네트워크 필요 | 현재 착수 가능 |
|---|---|---|
| 0 설계 | ✗ | ✅ 완료 |
| 1 유니버스·분류 | 문서 조사 수준 | ✅ 가능 (웹 검색 이용 가능) |
| 2 수집 | **✅ 필요** | ❌ **차단 — 조치 필요** |
| 2' 어댑터 감사 | 저장소 열람 필요 | △ 부분 가능 (`raw.githubusercontent.com` 도달 가능) |
| 3' 합성 검증 | ✗ | ✅ **가능 — 다음 우선순위** |
| 4~8 | ✗ (데이터 확보 후) | 데이터 의존 |
