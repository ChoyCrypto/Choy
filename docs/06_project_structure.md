# 06. 프로젝트 폴더 및 파일 설계

**작성일**: 2026-08-31
**원칙**: (1) 원본 불변 (2) 단방향 데이터 흐름 (3) 모든 산출물은 스크립트로 재생성 가능 (4) 수동 조작 금지

---

## 6.1 데이터 흐름

```
   외부 API ──► data/raw/ ──► data/processed/ ──► output/{tables,charts} ──► output/report/
   (수집기)      (불변)         (정제·파생)          (분석 산출)              (보고서)
        │            │                                    ▲
        └────────────┴──────────────► logs/ ◄─────────────┘
                                    (수집·검증·오류 기록)
```
- `data/raw/` 는 **읽기 전용**으로 취급한다. 수정이 필요하면 `data/processed/` 에서 처리하고 그 규칙을 코드로 남긴다.
- 어떤 스크립트도 상류(upstream) 디렉터리에 쓰지 않는다.

---

## 6.2 디렉터리 트리

```
Choy/
├── README.md                          # 프로젝트 개요·빠른 실행법
├── requirements.txt                   # 고정 버전 의존성
├── Makefile                           # 파이프라인 단계별 실행 진입점
├── .gitignore                         # 대용량 raw / 캐시 제외 규칙
│
├── data/
│   ├── raw/                           # ⛔ 원본 불변. 소스별 하위 디렉터리
│   │   ├── defillama/
│   │   │   ├── fees_<chain>_<YYYYMMDD>.json
│   │   │   └── fees_<chain>_<YYYYMMDD>.json.meta.json
│   │   ├── coingecko/
│   │   ├── growthepie/
│   │   ├── explorer/
│   │   ├── fred/
│   │   └── reference/                 # 수작업 관리 기준정보 (git 추적)
│   │       ├── chain_master.csv       # 체인 분류·매핑·표본판정·검증근거
│   │       ├── fee_split_rules.csv    # ⭐ 체인×기간 수수료 배분규칙 (표준화 입력)
│   │       ├── buyback_events.csv     # 바이백 공시 수작업 수집
│   │       └── mechanism_changes.csv  # EIP-1559/Merge/4844/SIMD-96/POL전환
│   │
│   └── processed/
│       ├── daily_panel.parquet        # 일간 정규화 패널 (중간 산출)
│       ├── monthly_panel.parquet      # 월간 집계 패널
│       ├── analysis_panel.parquet     # ⭐ 최종 분석 패널 (파생변수·필터 적용)
│       ├── analysis_panel.schema.json # 최종 패널의 열 정의·dtype·결측률
│       └── provider_crosswalk.csv     # ⭐ 제공업체 필드 ↔ 본 프로젝트 변수 매핑
│
├── src/
│   ├── __init__.py
│   ├── config.py                      # 경로·기간·파라미터·체인 유니버스 규칙 (단일 설정 지점)
│   ├── logging_setup.py               # 구조화 로깅 (logs/ 기록)
│   ├── http_client.py                 # 재시도·백오프·rate limit·응답감사 (§05 5.19)
│   ├── timeutils.py                   # UTC 정규화·월말 집계 (§05 5.15)
│   │
│   ├── verify_sources.py              # ① 소스 실측 검증 (스키마·최장이력·한도)
│   │
│   ├── collect_defillama.py           # ② 수수료·매출·TVL·스테이블코인·DEX
│   ├── collect_prices.py              # ② 가격 (coins.llama.fi 주, 대체소스 폴백)
│   ├── collect_marketcap.py           # ② 시총·공급량 (§04 §3.2 안 A/B/C 분기)
│   ├── collect_growthepie.py          # ② L2 DA 비용·활동지표
│   ├── collect_explorer.py            # ② 소각·온체인 공급량 (교차검증)
│   ├── collect_macro.py               # ② 무위험수익률(FRED)
│   ├── snapshot_archive.py            # ② 월간 스냅샷 아카이브 (§05 5.5)
│   │
│   ├── build_universe.py              # ③ point-in-time 체인 유니버스 구성 (§05 5.2)
│   ├── validate_raw.py                # ③ 원본 품질검사·커버리지 매트릭스·이상 플래그
│   ├── reconcile_sources.py           # ③ 소스 간 교차검증 및 괴리 보고
│   │
│   ├── build_panel.py                 # ④ raw → daily → monthly 패널
│   ├── features.py                    # ④ TAR·NEV·κ·rev_yield 등 연구개념 파생변수
│   │
│   ├── analysis_common.py             # ⑤ 공통: 추정기·표준오차·표 포맷·가드(assert)
│   ├── analysis_descriptive.py        # ⑤ 기술통계·P/S 배수·커버리지 (표1)
│   ├── analysis_q1_level.py           # ⑤ Q1 수준회귀 (표2)
│   ├── analysis_q2_contemp.py         # ⑤ Q2 동시점 수익률 (표3)
│   ├── analysis_q3_predict.py         # ⑤ Q3 예측회귀 + Fama-MacBeth (표4)
│   ├── analysis_q3_portfolio.py       # ⑤ Q3 포트폴리오 소트 (표5)
│   ├── analysis_q4_capture.py         # ⑤ Q4 포착비율 교차항 (표6)
│   ├── analysis_q5_hetero.py          # ⑤ Q5 L1/L2·소각/인플레 (표7)
│   ├── analysis_q6_emission.py        # ⑤ Q6 발행 상쇄·토큰당 실질매출 (표8)
│   ├── analysis_stationarity.py       # ⑤ 단위근·공적분 (R5)
│   ├── analysis_causality.py          # ⑤ 역방향·그랜저 (R3)
│   ├── analysis_robustness.py         # ⑤ R1~R10 일괄 실행 (표9)
│   │
│   ├── make_charts.py                 # ⑥ output/charts 생성
│   ├── make_tables.py                 # ⑥ output/tables 생성 (csv + markdown)
│   ├── make_synthetic_panel.py        # 🔧 오프라인 검증용 합성 패널 (§04 §4.1 옵션3)
│   └── run_all.py                     # 전체 파이프라인 오케스트레이션
│
├── notebooks/
│   ├── 01_data_exploration.ipynb      # 커버리지·결측·분포 탐색
│   ├── 02_revenue_marketcap.ipynb     # Q1 탐색
│   ├── 03_returns_growth.ipynb        # Q2·Q3 탐색
│   ├── 04_capture_emission.ipynb      # Q4·Q6 탐색
│   └── 99_scratch.ipynb               # 임시 (보고서 근거로 사용 금지)
│
├── output/
│   ├── charts/                        # PNG + SVG, 파일명 = 보고서 그림번호
│   ├── tables/                        # CSV(기계용) + MD(보고서 붙여넣기용)
│   └── report/
│       ├── report_draft.md            # 보고서 초안
│       ├── executive_summary.md       # 기관투자자용 1페이지 요약
│       └── figures_index.md           # 그림·표 목록과 생성 스크립트 매핑
│
├── docs/
│   ├── 01_research_design.md          # 연구설계·가설·계량모형
│   ├── 02_variables.md                # 변수 정의서 (데이터 딕셔너리)
│   ├── 03_data_sources.md             # 데이터 출처·엔드포인트·요금
│   ├── 04_data_availability.md        # 확보 가능성 실측 평가
│   ├── 05_analysis_pitfalls.md        # 함정과 대응·강건성 매핑
│   ├── 06_project_structure.md        # (본 문서)
│   ├── 07_execution_order.md          # 실행 순서·산출물 체크리스트
│   ├── methodology.md                 # 최종 방법론 (분석 후 확정)
│   └── adapter_audit.md               # 체인별 매출 정의 감사 결과 (§05 5.8)
│
└── logs/
    ├── collect_<YYYYMMDD>.log         # 수집 로그 (요청·응답코드·소요·재시도)
    ├── data_quality_<YYYYMMDD>.log    # 결측·이상치·플래그 기록
    ├── source_verification_<YYYYMMDD>.json
    └── errors_<YYYYMMDD>.log          # 실패 요청 전수 (조용한 실패 금지)
```

---

## 6.3 파일 명명 규칙

| 대상 | 규칙 | 예 |
|---|---|---|
| raw 파일 | `<지표>_<대상>_<수집일YYYYMMDD>.<ext>` | `fees_arbitrum_20260901.json` |
| 메타 파일 | raw 파일명 + `.meta.json` | `fees_arbitrum_20260901.json.meta.json` |
| 표 | `T<번호>_<주제>.{csv,md}` | `T06_capture_interaction.csv` |
| 강건성 표 | `R<번호>_<주제>.csv` | `R01_native_denominated.csv` |
| 차트 | `F<번호>_<주제>.{png,svg}` | `F03_ps_multiple_timeseries.png` |
| 로그 | `<단계>_<YYYYMMDD>.log` | `collect_20260901.log` |

---

## 6.4 코딩 규약

- **설정 단일화**: 기간·유니버스 규칙·winsorize 수준·유의수준 등 모든 파라미터는 `src/config.py` 에만 존재. 스크립트 내 하드코딩 금지.
- **순수 함수 우선**: 파생변수는 `DataFrame → DataFrame` 순수 함수로 작성해 단위 테스트 가능하게 한다.
- **가드(assert)**: 패널 유니크성(`chain_id`,`date`), 수익률 정의(§05 5.16), 결측 0치환 금지 등을 코드에 assert로 강제.
- **랜덤 시드 고정**: 부트스트랩·순열검정은 `config.SEED` 사용.
- **결정론적 재실행**: 동일 `data/raw` 에서 동일 `output` 이 나와야 한다. `src/run_all.py --check-reproducible` 로 해시 대조.
- **원본 보호**: `data/raw/` 에 쓰는 것은 `collect_*.py` 뿐. 다른 스크립트는 읽기 전용으로 여는 헬퍼만 사용.

---

## 6.5 git 관리 방침

- **추적**: 모든 코드, `docs/`, `data/raw/reference/*.csv`, `output/tables/*`, `output/report/*`, `logs/*.json`
- **`.gitignore`**: 대용량 API 원본(`data/raw/<source>/*.json`), `data/processed/*.parquet`, 노트북 실행 결과, 캐시
- **대안**: 원본 재현성은 `.meta.json`(엔드포인트 + 수집일 + sha256)로 보장하고, 필요 시 별도 스토리지에 아카이브
- 브랜치: `claude/blockchain-revenue-token-value-3nm9d3`
