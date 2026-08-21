# 스테이블코인 아비트라지 분석

달러화 스테이블코인과 비달러화 스테이블코인(EURC) 간 아비트라지 베이시스 분석 파이프라인.
산출물: `../reports/스테이블코인-아비트라지-분석-2026-08.docx`

## 실행

```bash
pip install pandas numpy matplotlib requests
npm install docx

python3 scripts/collect.py    # 일별 시세 수집 (902일) -> data/raw/
python3 scripts/analyze.py    # 베이시스·품질필터·통계 -> data/results.json
python3 scripts/charts.py     # 차트 8종 -> charts/
node    scripts/report.js     # Word 리포트 생성
```

## 데이터

`@fawazahmed0/currency-api` 의 npm 일별 배포 버전(불변 스냅샷)에서 USD 기준 환율을 추출한다.
`data/raw/` 는 재생성 가능하므로 버전 관리에서 제외했다.

## 주의

원시 피드에는 세 종류의 결함이 있으며(FRAX 티커 불연속, 2025년 USDC 시리즈 오염,
EURC 소스 전환 아티팩트) `analyze.py` 가 이를 필터링한다. 필터를 끄면 결론이 뒤집힌다.
자세한 내용은 리포트 3.3절 참조.
