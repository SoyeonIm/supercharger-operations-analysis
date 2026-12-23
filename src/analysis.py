"""Generate reproducible spatial evidence and illustrative release-gate cases."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from copy import deepcopy
from math import cos, radians
from html import escape
import json
from operations import validate_release

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    return json.loads((ROOT / name).read_text())

def scenarios():
    now = datetime(2026,12,24,3,0,tzinfo=timezone.utc)
    master = dict(site_id="DEMO-001",release_version="v2",physical_ready=True,
                  entrance="Gate A / B2",access_hours="24/7",policy_version="p2",eligibility="Tesla",stalls=8)
    shared = {k:v for k,v in master.items() if k not in ("physical_ready","stalls")}
    shared.update(published=True,observed_at=now.isoformat(),available=4,total=8)
    surfaces = {ch:dict(shared) for ch in ("app","vehicle","web")}
    specs = [
        ("ready","모든 검증 조건 충족",None,None,None,"모든 채널 게시본 대사 완료"),
        ("policy","차량 정책 버전 이전 상태","vehicle","policy_version","p1","차량 정책 최신본 게시 후 재검증"),
        ("stale","앱 관측값 11분 경과","app","observed_at",(now-timedelta(minutes=11)).isoformat(),"최신 앱 상태 수집 후 재검증"),
        ("physical","현장 승인 미완료","master","physical_ready",False,"현장 승인 담당자 확인"),
        ("availability","차량 가용 수만 다름","vehicle","available",2,"동적 수치 차이만으로 오류 확정하지 않음"),
        ("entrance","웹 진입 안내 누락","web","entrance","","웹 진입 안내 복구 후 재검증"),
        ("capacity","앱 가용 수가 총량 초과","app","available",9,"용량 집계 로직 및 원천 데이터 확인"),
    ]
    out=[]
    for key,label,channel,field,value,action in specs:
        m,s=deepcopy(master),deepcopy(surfaces)
        if channel:
            (m if channel=="master" else s[channel])[field]=value
        result=validate_release(m,s,now)
        out.append(dict(id=key,label=label,master=m,surfaces=s,action=action,**result))
    return {"as_of":now.isoformat(),"freshness_minutes":10,"scenarios":out}

def spatial_svg(points, geo):
    # Equirectangular projection adjusted at the map's midpoint. Clip provinces to the local viewport.
    w,h=660,470
    west,east,south,north=126.68,127.32,37.11,37.70
    scale=min((w-44)/((east-west)*cos(radians((south+north)/2))), (h-44)/(north-south))
    def xy(lon,lat):
        return w/2+(lon-(west+east)/2)*scale*cos(radians((south+north)/2)),h/2-(lat-(south+north)/2)*scale
    def path(coords):
        return " ".join("M"+" L".join(f"{x:.1f},{y:.1f}" for x,y in map(lambda p:xy(*p[:2]),ring))+" Z" for ring in coords)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="수도권 접근 안내 표시 차이 6개 사이트 지도"><title>수도권 접근 안내 표시 차이 6개 사이트</title><defs><clipPath id="clip"><rect width="{w}" height="{h}"/></clipPath></defs><rect width="{w}" height="{h}" fill="#e7eff4"/><g clip-path="url(#clip)">']
    colors={"Seoul":"#f0e7df","Incheon":"#dbe2e5","Gyeonggi":"#f2f4f3"}
    for f in geo["features"]:
        geom=f["geometry"]; name=f["properties"]["shapeName"]
        polygons=[geom["coordinates"]] if geom["type"]=="Polygon" else geom["coordinates"]
        for poly in polygons:
            parts.append(f'<path d="{path(poly)}" fill="{colors.get(name,"#f5f6f6")}" stroke="#9baeb7" stroke-width="1" fill-rule="evenodd"/>')
    for name,lon,lat in [("서울",126.95,37.62),("인천",126.72,37.42),("경기",127.22,37.29)]:
        x,y=xy(lon,lat); parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="14" fill="#60717b" text-anchor="middle">{name}</text>')
    for lon in [126.8,127,127.2]:
        x,_=xy(lon,north);parts.append(f'<path d="M{x:.1f} 0 V{h}" stroke="#738c9a" opacity=".18" stroke-dasharray="3 5"/><text x="{x+4:.1f}" y="16" font-size="10" fill="#617684">{lon:.1f}°E</text>')
    for lat in [37.2,37.4,37.6]:
        _,y=xy(west,lat);parts.append(f'<path d="M0 {y:.1f} H{w}" stroke="#738c9a" opacity=".18" stroke-dasharray="3 5"/><text x="6" y="{y-4:.1f}" font-size="10" fill="#617684">{lat:.1f}°N</text>')
    for p in points:
        x,y=xy(p["lon"],p["lat"])
        # The two Jamsil POIs overlap at this scale: keep their true points and offset only the labels.
        dx,dy={"3":(26,-22),"4":(-24,21)}.get(p["marker"],(0,0))
        parts.append(f'<g><title>{escape(p["label"])} · {p["lat"]}, {p["lon"]}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#ad2731" stroke="white" stroke-width="1.5"/>')
        if dx or dy:parts.append(f'<path d="M{x:.1f} {y:.1f} L{x+dx:.1f} {y+dy:.1f}" stroke="#ad2731" fill="none"/>')
        parts.append(f'<circle cx="{x+dx:.1f}" cy="{y+dy:.1f}" r="12" fill="#ad2731" stroke="white" stroke-width="2"/><text x="{x+dx:.1f}" y="{y+dy+4.4:.1f}" font-family="sans-serif" font-size="12" font-weight="700" fill="white" text-anchor="middle">{p["marker"]}</text></g>')
    # Approximate scale in kilometres along latitude of the view midpoint.
    km10=scale*10/111.2
    parts.append(f'</g><path d="M24 {h-25} h{km10:.2f}" stroke="#17212d" stroke-width="3"/><text x="24" y="{h-32}" font-size="12" fill="#17212d">약 10 km</text><text x="{w-24}" y="32" text-anchor="end" font-size="15" fill="#17212d">↑ N</text></svg>')
    return "".join(parts)

def main():
    points=read("data/site_coordinates.json")
    summary=read("output/summary.json")
    assert set(p["site_id"] for p in points)==set(x["record"] for x in summary["exceptions"] if x["rule"]=="ACCESS_DETAIL_GAP")
    (ROOT/"output/release_scenarios.json").write_text(json.dumps(scenarios(),ensure_ascii=False,indent=2)+"\n")
    (ROOT/"output/access_map.svg").write_text(spatial_svg(points,read("data/kor-adm1.geojson"))+"\n")

if __name__=="__main__": main()
