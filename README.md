# Supercharger Deployment & Operations Analysis

**Soyeon Im · Korea | Deployment & charging operations**

[분석 보고서 바로가기](https://soyeonim.github.io/supercharger-operations-analysis/)

충전소를 개통하는 것과 운전자가 실제로 충전소에 도착해 이용할 수 있는 상태를 만드는 것은 별개의 문제입니다. 국내 Tesla Supercharger 공개 목록과 상세 페이지를 대사하여, 개통 전후의 데이터 검증 과정에서 확인해야 할 예외를 조사했습니다.

## 분석 결과

| 데이터 범위 | 결과 |
|---|---:|
| 한국어 / 영어 공식 목록 항목 | 각 186개 |
| 상세 페이지 관측 | 28건 (17개 사이트 ID) |
| 한·영 상세 페이지 대사 | 11개 사이트 |
| 충전기 수·최대 출력 일치 | 11/11 |
| 접근 안내 필드 표시 차이 | 6/11 |

- **Site identity:** 가평휴게소 목록 항목 하나에 두 방향의 주소가 있고 별도 상세 ID가 확인됩니다. 반대로 덕평휴게소 양방향은 같은 주소를 사용하지만 별도 ID를 가집니다.
- **Capacity:** 덕평 양방향은 Tesla 기준 각각 8개 stall입니다. PlugShare의 NACS 8개와 CCS1 8개를 단순 합산하면 해당 사이트당 16개로 중복 집계됩니다.
- **Driver access:** 종각, 김포공항 등 표본에서 한국어 페이지의 층수·주차 구역·진입 안내가 영어 페이지에는 표시되지 않았습니다. 목록에서는 원주와 의왕의 별도 운영시간 안내도 확인했습니다.
- **Operational control:** 주소 또는 언어별 표시 이름 대신 안정적인 Site ID를 키로 사용하고, 물리적 stall과 connector를 분리하며, 출입 조건과 위치 정보의 채널별 검증을 개통 체크리스트로 연결합니다.

## Customer experience & deployment readiness

국내 8건과 해외 5건의 이용자 제보를 구조화하여 진입 정보, 주차·요금 조건, 현장 점유, 채널 동기화, 세션 진단으로 분류했습니다. 제보는 원인 확정이 아닌 시스템 검증 항목 선정에 사용했습니다.

- 실제 stall 가용 상태와 주차면 접근 가능성은 별개입니다.
- 주차 정책은 부지 운영자의 변경 시점 및 유효 조건과 연결해야 합니다.
- App / Vehicle / Web의 고정 필드는 master 버전과 대사하고, 동적 가용 수는 관측 시각을 기준으로 처리합니다.

자동화 구현: `validate_release()`에서 물리적 준비, 사이트·접근 정보·정책 버전, 채널 게시 여부, 관측 시각, 용량 정합성을 검사하고 HOLD 사유를 출력합니다. 정상·정책 불일치·시각 지연·현장 미승인 등 검사 시나리오 및 회귀 테스트로 검증하며, 라이브 시스템 연동은 포함하지 않습니다.


## Root-cause framework & spatial evidence

보고서에서 운영 문제를 **현상 → 원인 가설 → 제안 통제 → 검증 데이터**로 연결했습니다.

| 분석 축 | 검증할 현상 | 자동화 통제 제안 | 필요한 데이터 |
|---|---|---|---|
| Site identity | 방향별 별도 사이트가 하나로 집계 | Immutable Site ID + entrance ID + directional mapping | 상세 Site ID, 위치·진입구 좌표 |
| Discovery | locale별 접근 안내 차이 | 필수 진입 필드와 release version 대사 | 채널별 게시본·게시 시각 |
| Physical access | 충전 가능 표시 중 현장 진입 불가 | 장비 가용 상태와 주차면 접근성 분리 | 현장 점유·폐쇄 이벤트 |
| Host policy | 주차 요금 또는 운영시간 변경 | 유효일 기준 정책 변경 감지 및 재검수 | site host 정책·시행일 |
| Session | 충전 시작 실패 원인 불명확 | 세션 상태·실패 코드·시작 지연 모니터링 | 인증·전력공급 이벤트 로그 |

### Spatial evidence & deployment lifecycle

- 수도권 접근 안내 차이가 확인된 6개 Site ID를 Open Charge Map 좌표와 연결해 실지리 지도 및 필드별 비교표를 만들었습니다. 제3자 POI좌표는 실제 차량 진입구 또는 실시간 상태가 아닙니다.
- 실외 Tesla 충전소(미국)와 지하 일반 EV 충전면(노르웨이)의 사진은 현장 구조의 예시이며 국내 문제의 증거가 아닙니다.
- 부지 검토 → 설계·인허가 → 공사 → 개통 검수 → 운영의 단계별 승인 기준은 제안 프레임워크입니다. 실제 Tesla 내부 프로세스나 확정된 원인으로 단정하지 않습니다.
- 31개 규칙 검토 레코드는 주소 블록·목록 행·Site ID·주소 그룹 등 서로 다른 단위를 합산한 수입니다. 실제 장애 건수 또는 고유 충전소 수가 아닙니다.

**지도·사진 출처:** [geoBoundaries KOR ADM1](https://www.geoboundaries.org/api/current/gbOpen/KOR/ADM1/) (Natural Earth, public domain), [Open Charge Map](https://openchargemap.org/site/about) (CC BY 4.0; 개별 POI 출처는 보고서), [Inyokern Tesla Supercharger](https://commons.wikimedia.org/wiki/File:Tesla_Supercharger_Inyokern_California_2026_dllu.jpg) (Daniel Lu, CC BY-SA 4.0), [Bergen Klostergarasjen](https://commons.wikimedia.org/wiki/File:KLOSTERGARASJEN_bilparkering_d%C3%B8gn%C3%A5pent_parkeringsanlegg_P-hus_plan_E_ladestasjoner_for_elbiler_(24-hour_open_underground_garage_940_parking_spots_charging_stations_for_electrical_cars)_BERGEN_NORWAY_2025-09-25_IMG_2761.jpg) (Wolfmann, CC BY 4.0).


## Workflow

```mermaid
flowchart LR
    A["Official directory<br/>KR / EN"] --> B["Normalize<br/>address · access"]
    C["Site detail<br/>ID · stalls · kW"] --> D["Reconcile<br/>SQLite + Python"]
    B --> D
    E["PlugShare<br/>connector type"] --> D
    D --> F["Exception register"]
    F --> G["Proposed launch checks<br/>site · access · capacity"]
    F --> H["Report / QA"]
```

## 실행

Python 3.12, SQLite, unittest, GitHub Actions. 분석과 단위 테스트는 외부 패키지 없이 재현할 수 있으며 브라우저 테스트에는 Playwright와 Chromium이 필요합니다.

```bash
python src/audit.py
python src/operations.py
python src/analysis.py
python -m unittest discover -s tests -v
```

- `data/observations.json`: 2026-12-24 수집한 구조화 관측값 및 출처 URL (검색 인덱스 캐시 포함)
- `data/customer_cases.json`: 국내·해외 이용자 사례 13건 및 출처
- `src/operations.py`: 사례 분류 및 개통 검증 규칙
- `output/customer_analysis.json`: 사례 집계 및 검증 영역
- `src/analysis.py`: 지리 지도 및 가상 개통 검증 시나리오 생성
- `data/site_coordinates.json`, `data/kor-adm1.geojson`: POI 좌표 및 행정 경계
- `output/access_map.svg`, `output/release_scenarios.json`: 지도 및 검사 결과
- `src/audit.py`: 식별자, 주소, 용량, 접근 정보 비교와 예외 분류
- `output/summary.json`, `output/exceptions.csv`: 검증 결과
- `index.html`: 분석 보고서
- `tests/`: 회귀 테스트 및 Playwright 보고서 QA (desktop/mobile)

관측값은 공개 웹 페이지에 표시된 정보이며 App·Vehicle UI, 실제 충전기 상태, 내부 시스템 개통 기록은 직접 검증하지 않았습니다. 표시 차이는 장애나 오류 확정이 아니라 검토 대상입니다.

## Sources

[Tesla KR directory](https://www.tesla.com/ko_KR/findus/list/superchargers/South%2BKorea) · [Tesla EN directory](https://www.tesla.com/findus/list/superchargers/South%20Korea) · [Tesla Google Maps integration](https://www.tesla.com/support/charging/supercharger/google-map-integration) · [Tesla Supercharging](https://www.tesla.com/support/charging/supercharging) · [PlugShare Gangneung](https://www.plugshare.com/location/2420170) · [PlugShare Incheon](https://www.plugshare.com/location/2420171)

