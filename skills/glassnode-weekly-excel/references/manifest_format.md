# download_manifest.csv 형식 (수집 지시문 v2.1 산출물)

`normalize_csv.py`가 읽는 열. 열 순서는 자유, 헤더 이름은 아래와 같아야 한다.

| 열 | 필수 | 의미 |
|---|---|---|
| run_id | 권장 | 수집 실행 식별자 (예 `GN-20260909-01`). 엑셀 갱신도 이 값을 이어받는다 |
| target_date_utc | 권장 | 목표 기준일 `yyyy/mm/dd`. 없으면 `--target-date`로 지정하고 보고서에 적용 근거를 남긴다 |
| dataset_id | 필수 | GN01~GN09 |
| symbol | 권장 | BTC / ETH. layout.json과 다르면 중단 |
| metric_path | 권장 | Glassnode 지표 경로. layout.json과 다르면 중단 |
| file_name | 필수 | manifest 위치 기준 상대 경로 (예 `csv/GN04_BTC_....csv`) |
| sha256 | 권장 | 파일 해시. 다르면 중단 (`--skip-hash-check`로 우회 가능하나 보고서에 명시) |
| csv_unit | 필수 | `usd` / `percent` / `ratio`. CSV 숫자의 단위 |
| unit_evidence | 권장 | 단위를 확인한 근거 (화면값 대조 등) |
| resolution | 권장 | `1d` |
| currency, exchange | 선택 | 이전 설정과 같은지 비교용 |
| source_url | 권장 | 지표 페이지 URL. 엑셀 URL 셀 정정의 근거 |
| retrieved_at_utc | 권장 | `yyyy/mm/dd HH:mm:ss UTC`. 모르면 빈칸 |
| status | 권장 | `downloaded` 외의 값은 실패로 취급 |
| note | 선택 | 특이사항 |

## manifest가 없을 때

사용자가 CSV만 준 경우, 위 열로 manifest를 직접 작성한다.

- `dataset_id`·`metric_path`·`symbol`: CSV 헤더·파일명·사용자 설명으로 정한다. 파일명이나 보조 가격 열만으로 지표를 정하지 않는다. 확정할 수 없으면 그 지표는 반영하지 않고 보고한다.
- `csv_unit`: 헤더(예 `value_pct`), 사용자 제공 근거, 같은 날짜의 공개 화면값 대조로 정한다. 값의 크기만으로 정하지 않는다. 근거가 없으면 `unit_evidence`에 "미확정"을 적고 반영하지 않는다.
- `retrieved_at_utc`: 알 수 없으면 빈칸. `note`에 "수집 시각 미기록".
- `sha256`: 직접 계산해 적는다 (`sha256sum`).
- `run_id`: 새로 부여하고 보고서에 "사용자 제공 CSV, 수집 기록 없음"을 적는다.

CSV 열 인식: 시간 열은 `timestamp/t/date/time/datetime`, 값 열은 `value/v` 또는 지표 이름. 두 열뿐이면 나머지 열을 값으로 본다.
