# Supercharger Deployment & Operations Analysis

[분석 보고서](https://soyeonim.github.io/supercharger-operations-analysis/)

충전소의 물리적 개통뿐 아니라 운전자가 실제로 진입·이용할 수 있는 상태까지 확보하기 위해, 공개 자료에서 확인한 운영 리스크를 개통 검증 및 변경 관리 규칙으로 연결한 프로젝트입니다.

## 핵심 결과

| 분석 범위 | 결과 |
|---|---:|
| 한·영 공식 목록 | 각 186개 항목 (372행) |
| 진입 안내 필드가 추출된 목록 | 한국어 71/186, 영어 0/186 |
| 한국어 안내 표시 목록 행 중 상세 비교 대기 | 65/71 |
| 상세 페이지 관측 | 28건 / 17개 Site ID |
| 한·영 상세 정보 비교 | 11개 Site ID |
| 충전면 수 및 최대 출력 일치 | 11/11 |
| 접근 안내 표시 차이 | 6/11 |

- **사이트 식별·용량:** 가평휴게소는 한 목록 항목에 두 방향의 주소가 있으며, 덕평휴게소 양방향은 동일한 주소와 별도 Site ID를 갖습니다. 덕평은 공식 상세 페이지 기준 방향당 8개 충전면이지만 PlugShare의 NACS와 CCS1을 합산하면 16개가 됩니다. Site ID, stall, connector를 구분해야 합니다.
- **현장 접근:** 저장된 전체 목록의 언어별 진입 안내 필드 추출 범위를 독립 집계했습니다. 한국어 71개 중 6개는 동일 Site ID 상세 비교가 완료됐고, 65개는 후속 비교 대상입니다. 전체 목록을 Site ID로 매칭한 결과나 장애율은 아닙니다. 선별 상세 비교에서 확인한 6개 사이트는 지도와 비교표에 연결했습니다.
- **고객 경험:** 선별 이용자 제보 13건(국내 8, 해외 5)을 분류하고, 현장 접근 상태·주차 정책·고객 채널에 대한 검증 가설을 도출했습니다.
- **개통 검증:** 현장 준비 상태, 필수 정보, 정책 버전, 채널 게시 여부 및 갱신 시각, 충전면 수를 Python으로 검사해 READY / READY + WARNING / HOLD와 담당 기능·기한·기대값/관측값을 포함한 예시 티켓을 반환합니다. 개통 일정은 Critical path와 병렬 작업으로 구분합니다.

## 분석 과정

```mermaid
flowchart LR
  A["Collect<br/>공개 데이터·고객 제보"] --> B["Reconcile<br/>Python·SQLite 비교"]
  B --> C["Diagnose<br/>현상·원인 가설·리스크"]
  C --> D["Validate<br/>개통 검증·재검사"]
```

31개 검토 레코드는 주소 블록·목록 행·Site ID·주소 그룹 등 서로 다른 단위의 합이며, 장애 건수나 고유 충전소 수가 아닙니다. 선별 표본은 전체 네트워크의 오류율을 추정하지 않습니다. 고객 제보는 원인 확정이 아니라 가설 수립에 활용했습니다. 실제 Tesla 내부 데이터, 앱·차량 화면, 현장 장애 기록, 공사 일정, 운영 성과는 수집하지 않았습니다.

## 운영 관리 제안

- 프로젝트 일정: 전력 인입·시험 충전·개통의 선행 조건, 채널 사전 등록과 주차 정책 확정의 병렬 진행.
- Release gate: 필수 진입·현장 승인·정책·충전면 수는 Blocker. 보조 안내 차이는 동등한 경로가 확인된 경우에만 Warning(개통 후 48시간 내 보완). 관측 허용 시간은 채널별 예시 설정이며 실제 SLA가 아닙니다.
- Incident triage: 고객 이용 영향과 안전 위험에 따라 우선순위 설정, 담당 기능 배정, 복구 및 재검사.
- KPI: Stall availability, session start success, 30일 재발률을 운영 로그와 티켓으로 측정하도록 정의. 실측 결과가 아닌 지표 설계입니다.

## 실행

Python 3.12, SQLite, unittest, GitHub Actions. 브라우저 QA에는 Playwright와 Chromium이 필요합니다.

```bash
python src/audit.py
python src/operations.py
python src/analysis.py
python src/evidence.py
python -m unittest discover -s tests -v
```

- `data/observations.json` — 원본 관측값
- `data/SOURCES.md` — 데이터 및 이미지·지도 이용 기록
- `data/customer_cases.json` — 이용자 제보 및 확인 가설 13건
- `data/site_coordinates.json`, `data/kor-adm1.geojson` — 공개 POI 좌표와 행정경계
- `src/audit.py`, `src/operations.py`, `src/analysis.py` — 자료 비교, 개통 검사, 지도 및 가상 시나리오 생성
- `src/evidence.py` — 전체 목록의 진입 안내 필드 집계 및 핵심 수치 감사 자료 생성
- `output/metric_register.csv` — 핵심 지표의 계산식·분자·분모·원본 위치 및 범위
- `output/directory_coverage.csv` — 전체 372개 목록 행별 필드 및 검토 대기 여부
- `output/detail_pair_review.csv` — 동일 Site ID 한·영 상세 비교 11건
- `output/` — 기타 검토 CSV·JSON, 지도 SVG, 검사 결과
- `index.html` — 분석 보고서
- `tests/` — 단위 테스트 및 데스크톱·모바일 브라우저 QA
