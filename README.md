# 블록체인 매출과 토큰 가치의 연결성 — 패널 실증분석

기관투자자용 리서치 프로젝트. 온체인 매출 데이터와 토큰 시장 데이터를 결합한 **재현 가능한 패널 회귀분석**.

**현재 단계**: Phase 0 — 연구 설계 완료. **데이터 수집 및 분석 미착수.**

---

## 연구 질문

1. 블록체인 매출이 높은 네트워크일수록 토큰 시가총액도 높은가? (Q1)
2. 매출 증가율이 높은 네트워크의 토큰 수익률도 높은가? (Q2)
3. 현재 매출과 매출 증가율이 향후 토큰 수익률을 설명·예측하는가? (Q3)
4. 소각·바이백·스테이킹을 통한 **매출 포착** 이 관계를 좌우하는가? (Q4)
5. L1/L2, 인플레이션형/소각형 간 차이가 있는가? (Q5)
6. 발행·인센티브가 매출보다 빠르면 토큰 가치로 연결되지 않는가? (Q6)

**중심 가설**: 매출 자체가 아니라 **토큰에 귀속되는 순경제가치(NEV = 토큰귀속매출 − 신규발행가치)** 가 토큰 가치와 연결된다.

---

## 문서 (읽는 순서)

| 문서 | 내용 |
|---|---|
| [`docs/01_research_design.md`](docs/01_research_design.md) | 연구 설계, 가설, 매출 4단 분해, 계량모형 A~F, 추론 전략 |
| [`docs/02_variables.md`](docs/02_variables.md) | 변수 정의서(데이터 딕셔너리), 파생 의존관계, 기록 의무 |
| [`docs/03_data_sources.md`](docs/03_data_sources.md) | 데이터 출처, 엔드포인트, 무료/유료, 검증상태 |
| [`docs/04_data_availability.md`](docs/04_data_availability.md) | **확보 가능성 실측 평가** — 환경 제약과 병목 |
| [`docs/05_analysis_pitfalls.md`](docs/05_analysis_pitfalls.md) | 분석상 함정 19개와 대응, 강건성 매핑 |
| [`docs/06_project_structure.md`](docs/06_project_structure.md) | 폴더·파일 설계, 명명 규칙, 코딩 규약 |
| [`docs/07_execution_order.md`](docs/07_execution_order.md) | 실행 순서와 단계별 게이트 |

---

## ⚠️ 착수 전 확인해야 할 두 가지

### 1. 네트워크 이그레스 차단 (실측 확인됨)
본 원격 환경은 `api.llama.fi`, `api.coingecko.com` 등 데이터 API 도메인에 대해 프록시가 **403 CONNECT (policy denial)** 를 반환한다. `curl` 과 `WebFetch` 모두 차단된다. 분석 스택 설치(pypi)와 `raw.githubusercontent.com` 은 도달 가능하다.
→ 상세 및 3가지 해소 방안: [`docs/04_data_availability.md` §4.1](docs/04_data_availability.md)

### 2. 시가총액 장기 이력 (유일한 예산 결정 지점)
**가격**은 무료로 전 이력 확보가 가능하지만(DefiLlama Coins), **유통 시가총액의 장기 이력**은 무료 소스가 취약하다(CoinGecko 무료 티어는 과거 365일 제한). Q1·Q3·Q6이 여기에 의존한다.
→ 무료안(공급량 온체인 재구성) / 유료안(월 $35 수준, 1회성 수집 후 해지 가능) 비교: [`docs/03_data_sources.md` §3.2](docs/03_data_sources.md)

---

## 현재 저장소 상태

```
현재 존재         : docs/ (설계 문서 7종), data/raw/reference/ (기준정보 템플릿 3종),
                    폴더 스켈레톤, requirements.txt, .gitignore
Phase 1 이후 작성 : src/ (수집·검증·패널·분석 스크립트), Makefile, notebooks/,
                    output/ 산출물
```
`docs/06_project_structure.md` 의 트리는 **목표 구조**이며, 아직 생성되지 않은 파일을 포함한다.

---

## 분석 환경 (설치 검증 완료)

```
Python 3.11.15
pandas 3.0.5 | numpy 2.4.6 | statsmodels 0.15.0
linearmodels 7.0 | matplotlib 3.11.1 | pyarrow 25.0.1
```
```bash
pip install -r requirements.txt
```

---

## 원칙

- **원본 불변**: `data/raw/` 는 읽기 전용. 모든 정제는 코드로 `data/processed/` 에서.
- **완전한 출처 기록**: 모든 원본에 `.meta.json`(엔드포인트·수집일시·HTTP 상태·행수·기간·sha256·수집기 git sha).
- **재현 가능**: `data/processed` 와 `output` 을 지우고 재실행하면 동일 결과(해시 대조).
- **사전 등록**: 주 사양 6개는 데이터 수집 이전에 확정(본 커밋이 시점 증거). 사후 탐색은 별도 표기.
- **인과 주장 금지**: 본 연구는 서술적·예측적 분석이며 인과추론이 아니다.
