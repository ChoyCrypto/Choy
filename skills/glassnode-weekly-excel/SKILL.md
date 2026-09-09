---
name: glassnode-weekly-excel
description: Glassnode에서 받은 CSV(BTC·ETH 가격, 펀딩비, 무기한 미결제약정, ATM 내재변동성, 25델타 스큐, 도미넌스)를 최신 "디지털자산 Weekly 데이터" 엑셀 복사본의 원천 영역·차트용 보고 영역에 반영하고, 기존 Excel 차트 7개의 참조·캐시·날짜축을 늘려 LibreOffice 재계산으로 검증한 뒤 change_log·qa_report·RUN_REPORT를 낸다. 사용자가 Glassnode CSV, Weekly 엑셀 갱신, 원천·보고값 대조, 주간 데이터 반영, "이번 주 엑셀 업데이트", 펀딩비/OI/스큐/IV/도미넌스 데이터를 엑셀에 넣어 달라고 하면 — "차트"나 "검증"이라는 말이 없어도 — 이 스킬을 사용한다. 엑셀 차트가 있는 파일에 데이터를 추가하는 요청(openpyxl로 열면 차트가 사라지는 상황)에도 이 스킬의 스크립트가 필요하다. 브라우저 수집과 API 호출은 별도 지시문(수집 v2.1)에서 수행하며 이 스킬은 하지 않는다.
---

# Glassnode CSV → Weekly 엑셀 갱신

## 이 스킬이 하는 일

받은 CSV를 기준으로 최신 Weekly 엑셀의 **복사본**을 만들고, 대상 7개 시트의 원천 영역·차트용 보고 영역·기존 차트 7개를 함께 갱신한 뒤 검증 기록과 보고서를 낸다. 기준 파일 전체는 13개 시트·12개 차트이며, ETF 시트 3개·상관계수·TOTAL2·TOP 10과 그 차트 5개는 **절대 수정하지 않고** 바이트 단위로 보존한다(검증 스크립트가 확인한다). 원본 엑셀과 다운로드 CSV도 수정하지 않는다.

왜 스크립트를 쓰는가: openpyxl로 열어 저장하면 차트·도형이 사라지고, pandas로 다시 쓰면 서식·수식이 날아간다. 이 스킬의 스크립트는 .xlsx 패키지 안의 XML 파트 중 대상 시트·대상 차트만 고치고 나머지는 그대로 복사한다. 손으로 셀을 옮기다 생기는 행 밀림, 캐시 불일치, 단위 100배 오류도 스크립트가 막는다. **직접 openpyxl/pandas로 파일을 저장하지 말 것.**

## 준비

입력: 최신 Weekly 엑셀(이전 갱신과 다른 소스의 수동 작업까지 반영된 것), CSV 원본, `download_manifest.csv`, 수집 보고서. `20260904 디지털자산 Weekly 데이터.xlsx`는 양식 검토 기준일 뿐, 매주 고정 입력이 아니다.

환경:

```bash
pip install openpyxl lxml pymupdf          # lxml: XML 편집, pymupdf: 차트 렌더링(선택)
which soffice || apt-get install -y libreoffice-calc   # 재계산·렌더링. 없으면 재계산 미검증 → DRAFT
```

실행 폴더는 수집 단계 폴더를 이어 쓴다(`references/report_template.md`). 아래에서 `RUN`은 그 폴더, `S`는 이 스킬 폴더다. 재실행은 회차를 구분해 덮어쓰지 않는다.

## 절차

각 단계의 stdout(JSON 요약)을 읽고 다음 단계로 간다. 스크립트가 중단하면 이유가 출력된다. 중단 원인을 코드 우회로 넘기지 말고 원인을 해결하거나 보고한다.

### 1. 구조 대조

```bash
python $S/scripts/inspect_workbook.py "RUN/… Weekly 데이터.xlsx" --layout $S/references/layout.json --json RUN/logs/structure_base.json
```

시트·헤더·시작일·차트 참조가 `layout.json`과 맞는지 PASS/FAIL로 나온다. 정상적인 행 증가, 해시 변경, 새 날짜는 불일치가 아니다. FAIL이 있으면 `references/layout.md`대로 `layout.json` 복사본을 고쳐 이후 단계에 넘기고, 대응 위치를 확정할 수 없는 항목만 사용자에게 확인한다. 출력의 `gaps`(날짜 빠진 행), `text`(문자열 날짜), `fmt`는 정정 대상 후보이므로 기억해 둔다.

### 2. 정규화

```bash
python $S/scripts/normalize_csv.py --manifest RUN/download_manifest.csv --layout $S/references/layout.json \
  --out RUN/data/normalized/normalized.csv --transform-log RUN/logs/transform_manifest.csv > RUN/logs/normalize_summary.json
```

해시·지표·단위를 manifest와 대조하고, 타임스탬프를 UTC 날짜로, CSV 단위를 원천 저장 단위로 바꾼다. `problems`가 비어 있어야 한다. 단위 미확정·해시 불일치·값 충돌은 여기서 멈춘다 — 단위가 틀리면 모든 차트가 틀리기 때문에 값의 크기로 추정하지 않는다. `common_latest_date_T`가 목표일보다 빠르면 이번 결과는 DRAFT다(이유: `references/rules.md` §3).

manifest가 없으면 `references/manifest_format.md`대로 직접 작성한다. 모르는 수집 시각은 빈칸으로 둔다.

### 3. 엑셀 반영

```bash
python $S/scripts/update_workbook.py --base "RUN/… Weekly 데이터.xlsx" --normalized RUN/data/normalized/normalized.csv \
  --layout $S/references/layout.json --target-date <manifest의 target_date_utc> \
  --out-dir RUN/outputs --run-date <한국시각 YYYYMMDD> --run-id <manifest run_id> \
  --change-log RUN/logs/change_log.csv --summary RUN/logs/update_summary.json
```

하는 일: 원천 영역을 날짜 키로 갱신(신규 행, CSV 기준 과거 정정, 결측은 빈칸·기존값 보존 후 미검증 표시), 보고 영역을 같은 날짜 원천으로 확장(복제 열은 기존 방식 유지, OI÷10억·스큐×100·ETH/BTC는 수식, 상수로 남은 구간은 수식으로 정비), 문자열 날짜·표시 형식을 `yyyy/mm/dd` 날짜값으로 통일, 날짜 누락 행 복원, URL 셀 정정, 차트 7개의 참조 종료행·캐시·날짜축 최대값 갱신, `fullCalcOnLoad` 설정. 출력 파일명은 T가 목표일보다 빠르면 `_DRAFT`가 붙는다.

stdout의 시트별 요약과 `change_log.csv`의 사유별 건수를 읽고, 예상 밖의 대량 정정(예: 과거값 수백 건 정정)이 있으면 단위나 layout 오류를 의심하고 멈춘다.

### 4. 검증

```bash
python $S/scripts/verify_workbook.py --base "RUN/… Weekly 데이터.xlsx" --updated "RUN/outputs/…_갱신.xlsx" \
  --normalized RUN/data/normalized/normalized.csv --layout $S/references/layout.json --target-date <목표일> \
  --qa-report RUN/logs/qa_report.csv --summary RUN/logs/verify_summary.json --work-dir RUN/tmp --render
```

검사: 시트 목록·순서, 차트 12개 보존, 대상 밖 파트 바이트 동일, 날짜 연속·종료일·표시 형식, 원천값=정규화값, 보고값·수식·캐시=같은 날짜 원천 기반 기대값, 대조 표본 5개 이상 날짜, URL, 차트 참조·ptCount·캐시값·축, **LibreOffice 재계산본의 수식값 대조**, 새 오류값(`#REF!` 등) 없음. `--render`는 시트별 PNG를 만든다 — 대상 7개 시트 페이지를 열어 차트 마지막 날짜가 T인지 눈으로 확인한다. `judgement`가 COMPLETE / DRAFT / DO_NOT_DELIVER로 나온다.

FAIL이 나오면 허용오차를 넓히거나 검사를 빼지 말고 원인을 고친 뒤 3~4단계를 다시 한다. 판정이 DRAFT인데 파일명에 `_DRAFT`가 없으면 이름을 바꾼다. DO_NOT_DELIVER면 결과 엑셀을 내지 않고 원본을 유지한 채 오류 보고서만 낸다.

### 5. 보고

```bash
python $S/scripts/write_run_report.py --normalize RUN/logs/normalize_summary.json --update RUN/logs/update_summary.json \
  --verify RUN/logs/verify_summary.json --change-log RUN/logs/change_log.csv --out RUN/outputs/RUN_REPORT.md --run-date <YYYYMMDD>
```

뼈대를 읽고 "대상 밖 점검 사항"을 채우고 문장을 다듬는다(문체·순서: `references/report_template.md`). 로그에 없는 검사를 했다고 적지 않는다. 사용자에게는 결과 파일·판정·T·정정 건수·미검증 항목을 짧게 요약한다.

## 대조만 요청받은 경우

"엑셀과 CSV가 맞는지 봐 달라"면 2단계까지 하고 `verify_workbook.py`를 `--base`와 `--updated`에 **같은 원본 파일**을 넣어 돌린다. 갱신 없이 원천·보고·차트의 불일치, 누락 날짜, 형식 문제가 `qa_report.csv`에 남는다. 파일은 만들지 않는다.

## 판단이 필요한 지점

- **기준일**: manifest의 `target_date_utc`와 `run_id`를 이어받는다. 없을 때만 사용자 지정일 또는 실행 시각 기준 마감된 최근 UTC 날짜를 쓰고 그 근거를 적는다.
- **기간 변경 금지**: 1월 자료를 표 앞에 끼워 넣거나, 원천을 차트 표시 기간만 남기고 줄이거나, 연도 전환을 이유로 과거를 지우지 않는다. CSV는 2026/01/01부터 보관하지만 표 시작일은 layout대로다. 사용자가 명시적으로 지시할 때만 바꾼다.
- **보존값**: CSV에 없는 날짜의 기존 값은 남기되 검증된 값처럼 다루지 않는다(qa_report UNVERIFIED → DRAFT).
- **차트**: 개체·종류·계열 순서·색·제목·범례·축·위치·크기를 유지한다. 이미지로 대체하지 않는다. 세로축 경계에 값이 잘리면 그 경계만 조정하고 기록한다(스크립트는 날짜축 최대만 만진다).
- **대상 밖에서 본 문제**(ETF 날짜 불일치, 합계 0, TOP 10 라벨)는 보고서에 적고 고치지 않는다. 이미 정정된 항목은 다시 바꾸지 않는다(`references/known_issues.md`).
- **완료 문구**: "Glassnode 대상 범위 갱신 완료"까지만. 전체 Weekly 발간 검증이 아니다. 필수 지표의 미지원·접근 제한·미갱신은 성공이 아니다.

## 참고 파일

- `references/rules.md` — 지표·단위표, 날짜·T·결측·과거 정정·허용오차·판정 조건
- `references/layout.md` + `layout.json` — 시트별 열·시작일·차트 참조, 실제 파일이 다를 때 고치는 법
- `references/known_issues.md` — 기준 파일의 정정 대상과 대상 밖 점검 사항
- `references/manifest_format.md` — 수집 목록 형식, manifest 없이 CSV만 받았을 때
- `references/report_template.md` — 폴더 구조, 결과물, 보고 문체
- `scripts/` — `inspect_workbook.py`, `normalize_csv.py`, `update_workbook.py`, `verify_workbook.py`, `write_run_report.py` (공통 모듈 `gn_common.py`). 각 스크립트 `--help`에 인자 설명이 있다.
