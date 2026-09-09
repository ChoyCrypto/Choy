# 결과물과 보고 문체

## 실행 폴더

수집 단계의 실행별 폴더를 이어 쓴다. 재실행은 회차를 붙여(`run_20260909_02`) 기존 결과를 덮어쓰지 않는다.

```
<run>/
  csv/…                          다운로드 원본 (수정 금지)
  download_manifest.csv          수집 목록
  collection_report.md           수집 보고서
  data/normalized/normalized.csv 정규화 일별 데이터
  logs/transform_manifest.csv    지표·CSV 단위·원천 단위·변환식·근거
  logs/change_log.csv            지표·날짜·시트·셀·이전값·변경값·사유
  logs/qa_report.csv             검사항목·대상·판정·상세
  logs/*_summary.json            스크립트 요약(보고서 작성 근거)
  outputs/YYYYMMDD 디지털자산 Weekly 데이터_갱신.xlsx   (미완료면 _DRAFT)
  outputs/RUN_REPORT.md
  tmp/                           LibreOffice 재계산본·렌더링 PNG (납품 대상 아님)
```

파일명의 YYYYMMDD는 **한국 시각 실행일**이다.

## RUN_REPORT.md 순서

`write_run_report.py`가 뼈대를 만든다. 순서는 고정: **결과 → 기준일·범위 → 수정 사항 → 미갱신·미검증 항목 → 대상 밖 점검 사항 → 결과물**.

- 표는 명사형, 설명은 수행한 사실이 드러나는 문장("LibreOffice로 재계산해 수식 205개를 대조했다").
- 실시하지 않은 검사를 통과로 적지 않는다. "Excel 직접 열기 미실시"는 항상 적는다.
- 측정하지 않은 절감 효과·정확도 수치를 적지 않는다.
- Glassnode 범위의 완료를 전체 Weekly 발간 검증 완료로 표현하지 않는다.
- 판정 문구: 완료면 "Glassnode 대상 범위 갱신 완료". DRAFT면 무엇이 부족한지 첫 줄에 적는다.
- 성공 여부는 지표별(GN01~GN09)로 적는다. 대상 밖 시트는 `out_of_scope`로 표기한다.

## 사용자에게 보내는 요약(대화)

결과 파일 경로, 판정, T와 목표일, 정정 건수(원천 정정·수식 정비·날짜 복원·URL), 미검증 항목, 대상 밖 점검 사항. 표 하나와 문장 몇 줄이면 된다.
