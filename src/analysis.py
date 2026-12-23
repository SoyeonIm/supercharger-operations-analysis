"""Generate reproducible spatial evidence and illustrative release-gate cases."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from copy import deepcopy
from math import cos, radians
from html import escape
import json
from operations import FRESHNESS_MINUTES, validate_release

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    return json.loads((ROOT / name).read_text())

def scenarios():
    now = datetime(2026,12,24,3,0,tzinfo=timezone.utc)
    master = dict(site_id="DEMO-001",release_version="v2",physical_ready=True,
                  entrance="Gate A / B2",access_hours="24/7",policy_version="p2",eligibility="Tesla",stalls=8,parking_hint="Zone C")
    shared = {k:v for k,v in master.items() if k not in ("physical_ready","stalls")}
    shared.update(published=True,observed_at=now.isoformat(),available=4,total=8,access_detail_equivalent=True)
    surfaces = {ch:dict(shared) for ch in ("app","vehicle","web")}
    specs = [
        ("policy","차량 정책 버전 불일치 · HOLD",{"vehicle":{"policy_version":"p1"}}),
        ("warning","보조 주차 안내 누락 · WARNING",{"web":{"parking_hint":""}}),
        ("unverified","대체 진입 경로 미확인 · HOLD",{"web":{"parking_hint":"","access_detail_equivalent":False}}),
        ("ready","모든 검증 조건 충족 · READY",{}),
        ("stale","앱 최신 관측값 기한 초과",{"app":{"observed_at":(now-timedelta(minutes=11)).isoformat()}}),
        ("physical","현장 승인 미완료",{"master":{"physical_ready":False}}),
        ("availability","차량과 앱의 실시간 가용 수 차이",{"vehicle":{"available":2}}),
        ("entrance","필수 진입 안내 누락",{"web":{"entrance":""}}),
        ("capacity","가용 수가 전체 충전면 수 초과",{"app":{"available":9}}),
    ]
    out=[]
    for key,label,changes in specs:
        m,s=deepcopy(master),deepcopy(surfaces)
        for channel,changeset in changes.items():
            (m if channel=="master" else s[channel]).update(changeset)
        result=validate_release(m,s,now)
        action = ("개통 보류 · Blocker 해결 후 재검증" if result["decision"]=="HOLD"
                  else "개통 가능 · Warning 담당자 배정 후 48시간 내 보완" if result["tickets"]
                  else "검증 통과 · 실시간 가용 수는 채널별 관측 시점에 따라 달라질 수 있음")
        out.append(dict(id=key,label=label,master=m,surfaces=s,action=action,**result))
    return {"as_of":now.isoformat(),"freshness_minutes":FRESHNESS_MINUTES,"scenarios":out}

def spatial_svg(points, geo):
    """A local geographic map with direct labels; point positions are unchanged."""
    w, h = 720, 500
    west, east, south, north = 126.55, 127.44, 37.10, 37.70
    center_lat = (south + north) / 2
    scale = min((w-60)/((east-west)*cos(radians(center_lat))), (h-52)/(north-south))
    def xy(lon, lat):
        return w/2+(lon-(west+east)/2)*scale*cos(radians(center_lat)), h/2-(lat-center_lat)*scale
    def path(coords):
        return " ".join("M"+" L".join(f"{x:.1f},{y:.1f}" for x,y in map(lambda p:xy(*p[:2]),ring))+" Z" for ring in coords)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="수도권 6개 충전소 위치"><title>수도권 접근 안내 차이 6개 사이트</title><defs><clipPath id="clip"><rect width="{w}" height="{h}"/></clipPath></defs><rect width="{w}" height="{h}" fill="#dbe9ed"/><g clip-path="url(#clip)" font-family="Arial, Apple SD Gothic Neo, sans-serif">']
    colors={"Seoul":"#e8edeb","Incheon":"#f3f5f2","Gyeonggi":"#f8f9f6"}
    for f in geo["features"]:
        geom=f["geometry"]; name=f["properties"]["shapeName"]
        polygons=[geom["coordinates"]] if geom["type"]=="Polygon" else geom["coordinates"]
        for poly in polygons:
            parts.append(f'<path d="{path(poly)}" fill="{colors.get(name,"#f5f7f4")}" stroke="#c5d0cc" stroke-width="1.2" fill-rule="evenodd"/>')
    for name,lon,lat in [("서울",126.97,37.655),("인천",126.68,37.42),("경기도",127.31,37.29)]:
        x,y=xy(lon,lat)
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="17" font-weight="600" fill="#83948f" text-anchor="middle">{name}</text>')
    labels={"1":("김포공항 롯데몰",-18,-22,"end"),"2":("종각 센트로폴리스",-8,-25,"middle"),
            "3":("롯데월드타워",33,-22,"start"),"4":("롯데월드",33,23,"start"),
            "5":("한국잡월드",21,-8,"start"),"6":("동탄 그란비아스타",21,-8,"start")}
    for p in points:
        x,y=xy(p["lon"],p["lat"])
        label,dx,dy,anchor=labels[p["marker"]]
        # Exact POIs are small red dots. The two Jamsil labels have leader lines, not shifted coordinates.
        lx,ly=x+dx,y+dy
        parts.append(f'<g><title>{escape(p["label"])} · {p["lat"]}, {p["lon"]}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#b6293e" stroke="white" stroke-width="2"/>')
        ex=lx+(-5 if anchor=="start" else 5 if anchor=="end" else 0)
        parts.append(f'<path d="M{x:.1f} {y:.1f} L{ex:.1f} {ly-4:.1f}" stroke="#9b4856" stroke-width="1.4" fill="none"/><text x="{lx:.1f}" y="{ly:.1f}" font-size="14" font-weight="700" fill="#24363e" stroke="#fff" stroke-width="4" paint-order="stroke" text-anchor="{anchor}">{p["marker"]}. {escape(label)}</text></g>')
    km10=scale*10/111.2
    parts.append(f'</g><g font-family="Arial, sans-serif"><rect x="15" y="{h-62}" width="{km10+44:.1f}" height="47" rx="5" fill="white" opacity=".93"/><text x="29" y="{h-38}" font-size="12" fill="#41565e">10 km</text><path d="M29 {h-28} h{km10:.2f}" stroke="#41565e" stroke-width="2"/><rect x="{w-53}" y="15" width="38" height="47" rx="5" fill="white" opacity=".93"/><text x="{w-34}" y="35" text-anchor="middle" font-size="12" font-weight="700" fill="#41565e">N</text><path d="M{w-34} 40 v14 m-5 -8 l5 -6 l5 6" fill="none" stroke="#41565e" stroke-width="1.6"/></g></svg>')
    return "".join(parts)

def main():
    points=read("data/site_coordinates.json")
    summary=read("output/summary.json")
    assert set(p["site_id"] for p in points)==set(x["record"] for x in summary["exceptions"] if x["rule"]=="ACCESS_DETAIL_GAP")
    (ROOT/"output/release_scenarios.json").write_text(json.dumps(scenarios(),ensure_ascii=False,indent=2)+"\n")
    (ROOT/"output/access_map.svg").write_text(spatial_svg(points,read("data/kor-adm1.geojson"))+"\n")

if __name__=="__main__": main()
