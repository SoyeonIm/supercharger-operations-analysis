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

# Illustrative observation-age limits, not Tesla SLAs.
FRESHNESS_MINUTES = {"app": 10, "vehicle": 30, "web": 60}
CHANNEL_OWNER = {"app": "App Operations", "vehicle": "Vehicle UI",
                 "web": "Web Operations", "master": "Deployment / Field Operations"}

def validate_release(master, surfaces, now, freshness_minutes=None):
    """Readiness check for hypothetical channel snapshots.
    Essential fields must be verified; optional wayfinding differences can be
    released only after explicit confirmation of an equivalent usable route.
    """
    limits = FRESHNESS_MINUTES if freshness_minutes is None else freshness_minutes
    if any(type(limits.get(ch)) is not int or limits[ch] <= 0 for ch in CHANNEL_OWNER if ch != "master"):
        raise ValueError("positive freshness limits required for each channel")
    flags, tickets = [], []
    def flag(code, channel, *, warning=False, expected=None, observed=None, action=None):
        flags.append({"code":code,"channel":channel})
        tickets.append({
            "id": f'{master.get("site_id","UNKNOWN")}/{channel}/{code}',
            "severity": "WARNING" if warning else "BLOCKER",
            "owner": CHANNEL_OWNER[channel],
            "channel": channel, "code": code,
            "expected": expected, "observed": observed,
            "action": action or "원천 데이터 및 게시 상태 확인 후 동일 규칙으로 재검증",
            "due": "개통 후 48시간 이내" if warning else "개통 승인 전",
        })
    essential = ("site_id","release_version","entrance","access_hours","policy_version","eligibility")
    if not all(master.get(x) for x in essential):
        flag("MASTER_INCOMPLETE","master",action="필수 기준 정보 보완")
    if type(master.get("stalls")) is not int or master["stalls"] <= 0:
        flag("INVALID_MASTER_CAPACITY","master")
    if master.get("physical_ready") is not True:
        flag("PHYSICAL_NOT_READY","master",expected=True,observed=master.get("physical_ready"),
             action="현장 승인 및 시험 충전 결과 확인")
    for ch in ("app","vehicle","web"):
        s = surfaces.get(ch)
        if s is None:
            flag("CHANNEL_MISSING",ch); continue
        for k in essential:
            if s.get(k) != master.get(k):
                flag("FIELD_MISMATCH:"+k,ch,expected=master.get(k),observed=s.get(k),
                     action=("승인된 정책 버전 반영 및 요금·이용 조건 검증"
                             if k=="policy_version" else "승인된 기준 정보 반영 후 재검증"))
        if s.get("parking_hint") != master.get("parking_hint"):
            equivalent = (s.get("access_detail_equivalent") is True
                          and bool(master.get("entrance")) and s.get("entrance") == master.get("entrance"))
            flag("OPTIONAL_WAYFINDING_GAP",ch,warning=equivalent,
                 expected=master.get("parking_hint"),observed=s.get("parking_hint"),
                 action=("동등한 진입 경로 확인 완료 · 보조 안내 보완 및 재검증" if equivalent
                         else "대체 진입 경로의 실제 이용 가능 여부 확인"))
        if s.get("published") is not True:
            flag("NOT_PUBLISHED",ch)
        if not s.get("observed_at"):
            flag("TIMESTAMP_MISSING",ch)
        else:
            try:
                age = now - parse_ts(s["observed_at"])
                if age < timedelta(0) or age > timedelta(minutes=limits[ch]):
                    flag("STALE_OR_FUTURE",ch,expected=f"0–{limits[ch]} min",
                         observed=f"{age.total_seconds()/60:g} min",action="채널별 최신 관측값 확보 후 필수 정보 재검증")
            except (TypeError, ValueError):
                flag("TIMESTAMP_INVALID",ch)
        if type(s.get("available")) is not int or type(s.get("total")) is not int or not 0 <= s["available"] <= s["total"]:
            flag("INVALID_CAPACITY",ch)
        elif s["total"] != master.get("stalls"):
            flag("STALL_COUNT_MISMATCH",ch,expected=master.get("stalls"),observed=s["total"])
    decision = ("HOLD" if any(t["severity"] == "BLOCKER" for t in tickets)
                else "READY + WARNING" if tickets else "READY")
    return {"decision":decision,"flags":flags,"tickets":tickets}

def main():
    cases=json.loads((ROOT/"data/customer_cases.json").read_text())
    output=summarize(cases)
    (ROOT/"output/customer_analysis.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n")
    print(f"Classified {output['total']} selected customer reports")

if __name__=="__main__":
    main()
