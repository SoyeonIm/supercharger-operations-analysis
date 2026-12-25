"""Classify selected public customer reports by information to review."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = {
    "ACCESS_METADATA": ("진입 정보", "입구 좌표·층·구역·게이트 검토"),
    "POLICY_VERSION": ("주차·요금 조건", "주차 조건과 이용 안내 비교"),
    "PHYSICAL_ACCESS": ("현장 점유", "실제 충전면 접근 여부와 장비 상태 구분"),
    "SESSION_DIAGNOSTICS": ("충전 세션", "충전 시작 실패 여부와 관련 기록 확인"),
    "CHANNEL_SYNC": ("채널 정보 차이", "같은 시점의 앱·지도 표시 확인")
}

def summarize(cases):
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("duplicate evidence ID")
    for c in cases:
        if c["control"] not in CONTROLS or not c["source"].startswith("https://"):
            raise ValueError("invalid evidence")
        datetime.fromisoformat(c["date"])
    return {"total": len(cases), "market": dict(Counter(c["market"] for c in cases)),
            "controls": [{"id": k, "label": v[0], "check": v[1],
                          "count": sum(c["control"] == k for c in cases)} for k,v in CONTROLS.items()],
            "cases": cases}

def main():
    cases=json.loads((ROOT/"data/customer_cases.json").read_text())
    output=summarize(cases)
    (ROOT/"output/customer_analysis.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n")
    print(f"Classified {output['total']} selected customer reports")

if __name__=="__main__":
    main()
