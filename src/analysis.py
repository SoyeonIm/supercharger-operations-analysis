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
        ("ready","모든 검증 조건 충족",None,None,None,"모든 채널의 게시 정보 확인 완료"),
        ("policy","차량에 이전 정책이 표시됨","vehicle","policy_version","p1","차량 정책 최신본 게시 후 재검증"),
        ("stale","앱 정보 갱신 후 11분 경과","app","observed_at",(now-timedelta(minutes=11)).isoformat(),"최신 앱 상태 수집 후 재검증"),
        ("physical","현장 승인 미완료","master","physical_ready",False,"현장 승인 담당자 확인"),
        ("availability","차량과 앱의 이용 가능 수가 다름","vehicle","available",2,"시점에 따라 변하는 이용 가능 수는 차이만으로 오류 판정하지 않음"),
        ("entrance","웹 진입 안내 누락","web","entrance","","웹 진입 안내 복구 후 재검증"),
        ("capacity","앱의 이용 가능 수가 전체 충전면 수를 초과","app","available",9,"용량 집계 로직 및 원천 데이터 확인"),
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
