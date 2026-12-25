"""Rebuild the coverage review and traceable metric receipts from stored observations."""
from pathlib import Path
from collections import defaultdict
import csv
import json

if __package__:
    from .audit import audit
else:
    from audit import audit

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("floor", "zone", "gate", "parking", "ramp_note")

def build_evidence(data, customer_cases):
    result = audit(data)
    details = defaultdict(dict)
    for r in data["details"]:
        details[r["site_id"]][r["locale"]] = r
    pairs = []
    linked_ko_positions = set()
    for site_id, variants in sorted(details.items()):
        if not {"ko", "en"}.issubset(variants):
            continue
        ko, en = variants["ko"], variants["en"]
        gaps = [k for k in FIELDS if ko["access"][k] != en["access"][k]]
        if ko["association"] == "directory link":
            linked_ko_positions.add(ko["list_position"])
        pairs.append({
            "site_id": site_id, "ko_name": ko["name"], "ko_position": ko["list_position"],
            "en_position": en["list_position"], "ko_stalls": ko["stalls"], "en_stalls": en["stalls"],
            "ko_max_kw": ko["max_kw"], "en_max_kw": en["max_kw"],
            "capacity_match": int((ko["stalls"], ko["max_kw"]) == (en["stalls"], en["max_kw"])),
            "wayfinding_difference": int(bool(gaps)), "different_fields": " | ".join(gaps),
            "ko_access": json.dumps({k: ko["access"][k] for k in FIELDS}, ensure_ascii=False),
            "en_access": json.dumps({k: en["access"][k] for k in FIELDS}, ensure_ascii=False),
            "ko_observed_date": ko["observed_date"], "en_observed_date": en["observed_date"],
            "ko_source": ko["source_url"], "en_source": en["source_url"],
        })
    coverage = {}
    rows = []
    for locale in ("ko", "en"):
        source_rows = sorted((r for r in data["directory"] if r["locale"] == locale),
                             key=lambda r:r["list_position"])
        relevant = []
        for r in source_rows:
            access = r["access"]
            has = any(bool(access[k]) for k in FIELDS)
            paired = locale == "ko" and r["list_position"] in linked_ko_positions
            row = {
                "locale": locale, "list_position": r["list_position"], "name": r["name"],
                **{k: json.dumps(access[k], ensure_ascii=False) for k in FIELDS},
                "has_wayfinding_field": int(has),
                "restricted_hours": json.dumps(access["restricted_hours"], ensure_ascii=False),
                "paired_detail_review": int(paired) if locale == "ko" else "",
                "review_queue": int(has and not paired) if locale == "ko" else "",
                "observed_date": r["observed_date"], "source_url": r["source_url"],
            }
            rows.append(row)
            if has: relevant.append(row)
        coverage[locale] = {
            "list_rows": len(source_rows),
            "wayfinding_rows": len(relevant),
            "field_counts": {k: sum(bool(r["access"][k]) for r in source_rows) for k in FIELDS},
            "restricted_hours_rows": sum(bool(r["access"]["restricted_hours"]) for r in source_rows),
        }
        if locale == "ko":
            coverage[locale].update(
                paired_wayfinding_rows=sum(r["paired_detail_review"] for r in relevant),
                remaining_wayfinding_rows=sum(r["review_queue"] for r in relevant),
            )
    summary = {
        "directory": coverage,
        "detail_observations": result["detail_rows"],
        "unique_detail_site_ids": result["site_ids"],
        "paired_sites": result["paired_sites"],
        "capacity_matches": result["capacity_matches"],
        "wayfinding_differences": sum(p["wayfinding_difference"] for p in pairs),
        "customer_reports": len(customer_cases),
        "pair_comparison": [
            {
                "site_id": p["site_id"], "name": p["ko_name"],
                "capacity_match": bool(p["capacity_match"]),
                "wayfinding_difference": bool(p["wayfinding_difference"]),
                "ko_access": json.loads(p["ko_access"]),
                "en_access": json.loads(p["en_access"]),
            }
            for p in sorted(pairs, key=lambda p: (-p["wayfinding_difference"], p["site_id"]))
        ],
    }
    def urls(records, key="source_url"):
        return " | ".join(sorted({r[key] for r in records}))
    def dates(records, key="observed_date"):
        return " | ".join(sorted({r[key] for r in records}))
    directory = data["directory"]
    ko_rows = [r for r in directory if r["locale"] == "ko"]
    en_rows = [r for r in directory if r["locale"] == "en"]
    detail_rows = data["details"]
    ko = coverage["ko"]; en = coverage["en"]
    receipts = []
    def receipt(claim_id, metric, numerator, denominator, unit, computation, locator, sources, observation_date, limit):
        receipts.append(dict(claim_id=claim_id, metric=metric, numerator=numerator,
                             denominator=denominator, unit=unit, calculation=computation,
                             record_locator=locator, source_urls=sources,
                             observed_date=observation_date, scope_limit=limit))
    for locale, stats, records in (("ko",ko,ko_rows),("en",en,en_rows)):
        receipt("DIR_"+locale.upper()+"_ROWS",f"{locale.upper()} 공식 목록 항목",stats["list_rows"],"",
                "목록 행","COUNT(directory rows by locale)",
                f"directory_coverage.csv locale={locale}",urls(records),dates(records),
                "목록 행이며 고유 충전소 수가 아님")
        receipt("DIR_"+locale.upper()+"_WAY",f"{locale.upper()} 진입 안내 필드 관측",
                stats["wayfinding_rows"],stats["list_rows"],"목록 행",
                "SUM(any floor/zone/gate/parking/ramp_note) / COUNT(locale rows)",
                f"directory_coverage.csv locale={locale}, has_wayfinding_field=1",
                urls(records),dates(records),"저장된 추출 필드 기준; 현장 접근 상태 또는 일반 주소 안내의 유무 아님")
    receipt("DIR_KO_TOTAL","한국어 목록 중 상세 비교 완료·진입 안내 표시 항목",
            ko["paired_wayfinding_rows"],ko["wayfinding_rows"],"목록 행",
            "COUNT(has_wayfinding_field AND linked KO detail has same-Site-ID EN detail)",
            "directory_coverage.csv locale=ko, has_wayfinding_field=1, paired_detail_review=1",
            urls(ko_rows+detail_rows),dates(ko_rows+detail_rows),"동일 Site ID 상세 정보 비교, 현장 검증은 아님")
    receipt("DIR_KO_QUEUE","한국어 목록 중 추가 상세 비교 대상",ko["remaining_wayfinding_rows"],
            ko["wayfinding_rows"],"목록 행","KO wayfinding rows - paired wayfinding rows",
            "directory_coverage.csv locale=ko, review_queue=1",
            urls(ko_rows+detail_rows),dates(ko_rows+detail_rows),"검토 대기 항목이며 장애 건수 또는 고유 사이트 수가 아님")
    for ident,metric,num,den,unit,formula,locator,limit in [
        ("DETAIL_OBS","상세 페이지 관측",len(detail_rows),"","관측 건","COUNT(details)","data/observations.json details","언어별 상세 관측"),
        ("DETAIL_IDS","상세 Site ID",summary["unique_detail_site_ids"],"","Site ID","COUNT(DISTINCT site_id)","data/observations.json details.site_id","선별 관측"),
        ("PAIR_N","동일 Site ID 한·영 상세 비교",len(pairs),"","Site ID","COUNT(ko JOIN en ON site_id)","detail_pair_review.csv all rows","선별 표본"),
        ("PAIR_CAP","충전면 수·최대 출력 일치",summary["capacity_matches"],len(pairs),"Site ID","SUM(capacity_match) / COUNT(paired rows)","detail_pair_review.csv capacity_match=1","공개 표기 비교, 현장 실측 아님"),
        ("PAIR_ACCESS","진입 안내 표시 차이",summary["wayfinding_differences"],len(pairs),"Site ID","SUM(wayfinding_difference) / COUNT(paired rows)","detail_pair_review.csv wayfinding_difference=1","표시 차이이며 확정 오류 아님")
    ]:
        receipt(ident,metric,num,den,unit,formula,locator,urls(detail_rows),dates(detail_rows),limit)
    for site_id in ("450961","451014","463019","450864"):
        observed=[r for r in detail_rows if r["site_id"]==site_id]
        if not observed: continue
        stalls=observed[0]["stalls"]; power=observed[0]["max_kw"]
        receipt("STALL_"+site_id,"공식 상세 페이지 충전면 수",stalls,"","stall",
                "Read observed stalls",f"data/observations.json details.site_id={site_id}",
                urls(observed),dates(observed),"공개 표시값; 현장 실측 아님")
        receipt("POWER_"+site_id,"공식 상세 페이지 최대 출력",power,"","kW",
                "Read observed max_kw",f"data/observations.json details.site_id={site_id}",
                urls(observed),dates(observed),"최대 표시 출력; 실측 출력 아님")
        plugs=[r for r in data["connector_observations"] if r["site_id"]==site_id]
        if plugs:
            receipt("CONNECTOR_"+site_id,"커넥터별 표기 합산",sum(r["count"] for r in plugs),"",
                    "connector entry","SUM(connector_observations.count by site_id)",
                    f"data/observations.json connector_observations.site_id={site_id}",urls(plugs),
                    "원본 관측일 미기록","충전면 수로 환산하지 않음")
    for m in ("KR","해외"):
        subset=[r for r in customer_cases if r["market"]==m]
        receipt("VOC_"+("KR" if m=="KR" else "OTHER"),f"{m} 이용자 제보",len(subset),len(customer_cases),
                "선별 사례","COUNT(customer_cases by market)","data/customer_cases.json market="+m,
                urls(subset,"source"),dates(subset,"date"),"선별 제보로 장애 빈도·대표성 추정 불가")
    return summary, rows, pairs, receipts

def write_csv(path, rows):
    if not rows:
        raise ValueError(f"no records for {path}")
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(rows)

def main():
    data=json.loads((ROOT/"data/observations.json").read_text())
    cases=json.loads((ROOT/"data/customer_cases.json").read_text())
    summary, rows, pairs, receipts=build_evidence(data,cases)
    out=ROOT/"output"
    (out/"evidence_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    for name,records in (("directory_coverage.csv",rows),("detail_pair_review.csv",pairs),("metric_register.csv",receipts)):
        write_csv(out/name,records)
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
