# Supercharger Deployment & Operations Analysis

[분석 보고서](https://soyeonim.github.io/supercharger-operations-analysis/)

국내 슈퍼차저의 공개 정보에서 사이트 식별, 충전면 집계, 진입 안내의 차이를 비교하고 반복적인 데이터 검증을 자동화한 개인 분석 프로젝트입니다.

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
- **데이터 검증 자동화:** Python과 SQLite로 정보 일치 여부를 검사하고 검토 대상 CSV와 시각화를 생성합니다.

## 분석 과정

```mermaid
flowchart LR
  A["Collect<br/>공개 데이터·고객 제보"] --> B["Reconcile<br/>Python·SQLite 비교"]
  B --> C["Diagnose<br/>현상·원인 가설·리스크"]
  C --> D["Report<br/>검토 대상 CSV·시각화"]
```

31개 검토 레코드는 주소 블록·목록 행·Site ID·주소 그룹 등 서로 다른 단위의 합이며, 장애 건수나 고유 충전소 수가 아닙니다. 선별 표본은 전체 네트워크의 오류율을 추정하지 않습니다. 고객 제보는 원인 확정이 아니라 가설 수립에 활용했습니다. 실제 Tesla 내부 데이터, 앱·차량 화면, 현장 장애 기록, 공사 일정, 운영 성과는 수집하지 않았습니다.

## 운영 활용 제안

- 충전소 정보를 등록하거나 갱신할 때 동일 Site ID의 데이터와 충전면 수, 진입 안내를 비교하는 검사 규칙을 재사용합니다.
- 공개 정보 차이만으로 오류를 확정하지 않고 현장 안내, 최신 주차 조건, 고객 문의 등 추가 자료와 비교합니다.
- 실제 개통 승인·장애 대응 절차와 조직별 역할은 분석 범위에 포함하지 않습니다.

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
- `src/audit.py`, `src/operations.py`, `src/analysis.py` — 자료 비교, 이용자 제보 분류, 지도 생성
- `src/evidence.py` — 전체 목록의 진입 안내 필드 집계 및 핵심 수치 감사 자료 생성
- `output/metric_register.csv` — 핵심 지표의 계산식·분자·분모·원본 위치 및 범위
- `output/directory_coverage.csv` — 전체 372개 목록 행별 필드 및 검토 대기 여부
- `output/detail_pair_review.csv` — 동일 Site ID 한·영 상세 비교 11건
- `output/` — 기타 검토 CSV·JSON, 지도 SVG, 검사 결과
- `index.html` — 분석 보고서
- `tests/` — 단위 테스트 및 데스크톱·모바일 브라우저 QA
