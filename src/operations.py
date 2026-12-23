"""Customer evidence classification and proposed release-control checks."""
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = {
    "ACCESS_METADATA": ("진입 정보", "Deployment", "입구 좌표·층·구역·게이트 검토"),
    "POLICY_VERSION": ("주차·요금 조건", "Site host / Pricing", "정책 시행일·단위·할인 조건 대사"),
    "PHYSICAL_ACCESS": ("현장 점유", "Site host / Operations", "물리적 점유와 장비 가용 상태 분리"),
    "SESSION_DIAGNOSTICS": ("충전 세션", "Charging service / Integration", "충전 시작 결과·오류 유형 분류"),
    "CHANNEL_SYNC": ("채널 동기화", "Tools & Analytics / Vehicle UI", "동일 기준시점·버전 검증")
}

def summarize(cases):
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("duplicate evidence ID")
    for c in cases:
        if c["control"] not in CONTROLS or not c["source"].startswith("https://"):
            raise ValueError("invalid evidence")
        datetime.fromisoformat(c["date"])
    return {"total": len(cases), "market": dict(Counter(c["market"] for c in cases)),
            "controls": [{"id": k, "label": v[0], "owner": v[1], "check": v[2],
                          "count": sum(c["control"] == k for c in cases)} for k,v in CONTROLS.items()],
            "cases": cases}

def parse_ts(v):
    t = datetime.fromisoformat(v)
    if t.tzinfo is None:
        raise ValueError("timezone required")
    return t

def validate_release(master, surfaces, now, freshness_minutes=10):
    """Proposed readiness gate. Inputs are verified snapshots, not Tesla telemetry.
    Compare stable fields by release version, not volatile counts across time."""
    flags = []
    def flag(code, channel):
        flags.append({"code":code,"channel":channel})
    if not all(master.get(x) for x in ("site_id","release_version","entrance","access_hours","policy_version","eligibility")):
        flag("MASTER_INCOMPLETE","master")
    if type(master.get("stalls")) is not int or master["stalls"] <= 0:
        flag("INVALID_MASTER_CAPACITY","master")
    if master.get("physical_ready") is not True:
        flag("PHYSICAL_NOT_READY","master")
    for ch in ("app","vehicle","web"):
        s = surfaces.get(ch)
        if s is None:
            flag("CHANNEL_MISSING",ch); continue
        for k in ("site_id","release_version","entrance","access_hours","policy_version","eligibility"):
            if s.get(k) != master.get(k):
                flag("FIELD_MISMATCH:"+k,ch)
        if s.get("published") is not True:
            flag("NOT_PUBLISHED",ch)
        if not s.get("observed_at"):
            flag("TIMESTAMP_MISSING",ch)
        else:
            try:
                age = now - parse_ts(s["observed_at"])
                if age < timedelta(0) or age > timedelta(minutes=freshness_minutes):
                    flag("STALE_OR_FUTURE",ch)
            except (TypeError, ValueError):
                flag("TIMESTAMP_INVALID",ch)
        if type(s.get("available")) is not int or type(s.get("total")) is not int or not 0 <= s["available"] <= s["total"]:
            flag("INVALID_CAPACITY",ch)
        elif s["total"] != master.get("stalls"):
            flag("STALL_COUNT_MISMATCH",ch)
    return {"decision":"HOLD" if flags else "READY", "flags":flags}

def main():
    cases=json.loads((ROOT/"data/customer_cases.json").read_text())
    output=summarize(cases)
    (ROOT/"output/customer_analysis.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n")
    print(f"Classified {output['total']} selected customer reports")

if __name__=="__main__":
    main()
