"""Generate reproducible spatial evidence."""
from pathlib import Path
from math import cos, radians
from html import escape
import json

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    return json.loads((ROOT / name).read_text())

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
        parts.append(f'<g class="map-site" data-site="{escape(p["site_id"])}"><title>{escape(p["label"])} · {p["lat"]}, {p["lon"]}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#b6293e" stroke="white" stroke-width="2" class="pin-core"/>')
        ex=lx+(-5 if anchor=="start" else 5 if anchor=="end" else 0)
        parts.append(f'<path d="M{x:.1f} {y:.1f} L{ex:.1f} {ly-4:.1f}" stroke="#9b4856" stroke-width="1.4" fill="none"/><text x="{lx:.1f}" y="{ly:.1f}" font-size="14" font-weight="700" fill="#24363e" stroke="#fff" stroke-width="4" paint-order="stroke" text-anchor="{anchor}">{p["marker"]}. {escape(label)}</text></g>')
    km10=scale*10/111.2
    parts.append(f'</g><g font-family="Arial, sans-serif"><rect x="15" y="{h-62}" width="{km10+44:.1f}" height="47" rx="5" fill="white" opacity=".93"/><text x="29" y="{h-38}" font-size="12" fill="#41565e">10 km</text><path d="M29 {h-28} h{km10:.2f}" stroke="#41565e" stroke-width="2"/><rect x="{w-53}" y="15" width="38" height="47" rx="5" fill="white" opacity=".93"/><text x="{w-34}" y="35" text-anchor="middle" font-size="12" font-weight="700" fill="#41565e">N</text><path d="M{w-34} 40 v14 m-5 -8 l5 -6 l5 6" fill="none" stroke="#41565e" stroke-width="1.6"/></g></svg>')
    return "".join(parts)

def main():
    points=read("data/site_coordinates.json")
    summary=read("output/summary.json")
    assert set(p["site_id"] for p in points)==set(x["record"] for x in summary["exceptions"] if x["rule"]=="ACCESS_DETAIL_GAP")
    (ROOT/"output/access_map.svg").write_text(spatial_svg(points,read("data/kor-adm1.geojson"))+"\n")

if __name__=="__main__": main()
