# Supercharger Deployment & Operations Analysis

**Soyeon Im · Korea · 2026-12-24**

[분석 보고서](https://soyeonim.github.io/supercharger-operations-analysis/)

충전소의 물리적 개통뿐 아니라 운전자가 실제로 진입·이용할 수 있는 상태까지 확보하기 위해, 공개 자료에서 확인한 운영 리스크를 개통 검증 및 변경 관리 규칙으로 연결한 프로젝트입니다.

## 핵심 결과

| 분석 범위 | 결과 |
|---|---:|
| 한·영 공식 목록 | 각 186개 항목 |
| 상세 페이지 관측 | 28건 / 17개 Site ID |
| 한·영 상세 정보 비교 | 11개 Site ID |
| 충전면 수 및 최대 출력 일치 | 11/11 |
| 접근 안내 표시 차이 | 6/11 |

- **사이트 식별·용량:** 가평휴게소는 한 목록 항목에 두 방향의 주소가 있으며, 덕평휴게소 양방향은 동일한 주소와 별도 Site ID를 갖습니다. 덕평은 공식 상세 페이지 기준 방향당 8개 충전면이지만 PlugShare의 NACS와 CCS1을 합산하면 16개가 됩니다. Site ID, stall, connector를 구분해야 합니다.
- **현장 접근:** 일부 한·영 상세 페이지의 층·구역·게이트·램프 안내가 다릅니다. 수도권 6개 사이트를 지도와 비교표로 연결했습니다.
- **고객 경험:** 선별 이용자 제보 13건(국내 8, 해외 5)을 분류하고, 현장 접근 상태·주차 정책·고객 채널에 대한 검증 가설을 도출했습니다.
- **개통 검증:** 현장 준비 상태, 필수 정보, 정책 버전, 채널 게시 여부 및 갱신 시각, 충전면 수를 Python으로 검사해 READY / HOLD를 반환합니다. 부지·공사·전력 인입·시험 충전의 일정 관리는 가상 사례로 설명합니다.

## 분석 과정

```mermaid
flowchart LR
  A["Collect<br/>공개 데이터·고객 제보"] --> B["Reconcile<br/>Python·SQLite 비교"]
  B --> C["Diagnose<br/>현상·원인 가설·리스크"]
  C --> D["Validate<br/>개통 검증·재검사"]
```

31개 검토 레코드는 주소 블록·목록 행·Site ID·주소 그룹 등 서로 다른 단위의 합이며, 장애 건수나 고유 충전소 수가 아닙니다. 선별 표본은 전체 네트워크의 오류율을 추정하지 않습니다. 고객 제보는 원인 확정이 아니라 가설 수립에 활용했습니다. 실제 Tesla 내부 데이터, 앱·차량 화면, 현장 장애 기록, 공사 일정, 운영 성과는 수집하지 않았습니다.

## 실행

Python 3.12, SQLite, unittest, GitHub Actions. 브라우저 QA에는 Playwright와 Chromium이 필요합니다.

```bash
python src/audit.py
python src/operations.py
python src/analysis.py
python -m unittest discover -s tests -v
```

- `data/observations.json` — 원본 관측값 및 출처 URL
- `data/customer_cases.json` — 이용자 제보 및 확인 가설 13건
- `data/site_coordinates.json`, `data/kor-adm1.geojson` — 공개 POI 좌표와 행정경계
- `src/audit.py`, `src/operations.py`, `src/analysis.py` — 자료 비교, 개통 검사, 지도 및 가상 시나리오 생성
- `output/` — 검토 CSV·JSON, 지도 SVG, 검사 결과
- `index.html` — 분석 보고서
- `tests/` — 단위 테스트 및 데스크톱·모바일 브라우저 QA

## Sources

[Tesla KR directory](https://www.tesla.com/ko_KR/findus/list/superchargers/South%2BKorea) · [Tesla EN directory](https://www.tesla.com/findus/list/superchargers/South%20Korea) · [PlugShare 강릉 방향](https://www.plugshare.com/location/2420170) · [PlugShare 인천 방향](https://www.plugshare.com/location/2420171) · [ChargeX KPI guide](https://driveelectric.gov/news/kpi-ev-playbook)

지도: [geoBoundaries KOR ADM1](https://www.geoboundaries.org/api/current/gbOpen/KOR/ADM1/) (Natural Earth, public domain), [Open Charge Map](https://openchargemap.org/site/about) (CC BY 4.0, 개별 POI는 보고서에서 확인). 공개 POI는 정확한 차량 진입구나 현재 상태를 보장하지 않습니다.

사진: 국내 일반 EV 충전시설의 참고 사례이며 분석 대상 Tesla 현장의 사진이 아닙니다.
- [경기광주휴게소 광주방향, 2020](https://commons.wikimedia.org/wiki/File:2020-03-27_11.58.29_%EA%B2%BD%EA%B8%B0%EA%B4%91%EC%A3%BC%ED%9C%B4%EA%B2%8C%EC%86%8C_%EA%B4%91%EC%A3%BC%EB%B0%A9%ED%96%A5_%EC%A0%84%EA%B8%B0%EC%B0%A8_%EC%B6%A9%EC%A0%84%EC%86%8C.jpg) — 최광모, CC0
- [제주도청, 2019](https://commons.wikimedia.org/wiki/File:%EC%A0%9C%EC%A3%BC%EB%8F%84%EC%B2%AD%EC%9D%98_%EC%A0%84%EA%B8%B0%EC%B0%A8_%EC%B6%A9%EC%A0%84%EC%86%8C.jpg) — 대한민국역사박물관 현대사아카이브, 공공누리 제1유형
- 국내 Tesla 현장 기사 (사진 원문 링크): [서울 파르나스, 2017](https://zdnet.co.kr/view/?no=20170525131751) · [군산 주유소, 2019](https://zdnet.co.kr/view/?no=20190701102704)
