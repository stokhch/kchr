"""Выгружает данные OpenStreetMap по Карачаево-Черкесии в data/kchr-osm.geojson.

Граница республики, реки, дороги (trunk/primary/secondary), населённые пункты
и крупные озёра. Геометрия упрощается (Douglas–Peucker, 0.002°), координаты
округляются до 4 знаков. Данные © участники OpenStreetMap, ODbL.
"""
import json, math, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict

from shapely.geometry import LineString, MultiLineString, Point, Polygon, mapping
from shapely.ops import linemerge, polygonize, unary_union

NAME = "Карачаево-Черкесская Республика"
TOL = 0.002
MIN_LAKE_KM2 = 0.05
MAX_BYTES = 1_500_000
ENDPOINTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
UA = {"User-Agent": "kchr-portal-osm-fetcher/1.0 (github.com/stokhch/kchr)"}
ROOT = os.path.join(os.path.dirname(__file__), "..", "data")

HEAD = "[out:json][timeout:300];"
# В OSM республика надёжнее всего находится по коду ISO 3166-2.
REL = 'rel["boundary"="administrative"]["ISO3166-2"="RU-KC"]'
# Поиск по area() на публичных серверах упирается в таймаут, поэтому берём
# рамку вокруг республики, а лишнее обрезаем по границе уже в Python.
BBOX = "(43.0,40.7,44.6,42.8)"
QUERIES = [
    f"{HEAD}{REL};out geom;",
    f'{HEAD}way["waterway"="river"]{BBOX};out geom;',
    f'{HEAD}way["highway"~"^(trunk|primary|secondary)$"]{BBOX};out geom;',
    f'{HEAD}node["place"~"^(city|town|village)$"]{BBOX};out;',
    f'{HEAD}way["natural"="water"]{BBOX};out geom;',
]


def overpass(query, nonempty=False):
    data = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for attempt in range(3):
        for url in ENDPOINTS:
            try:
                req = urllib.request.Request(url, data=data, headers=UA)
                with urllib.request.urlopen(req, timeout=400) as r:
                    body = r.read()
                try:
                    j = json.loads(body)
                except ValueError:
                    raise ValueError("не JSON: " + " ".join(body[:1500].decode("utf-8", "replace").split()))
                if j.get("remark"):
                    raise ValueError("remark: " + j["remark"])
                if nonempty and not j.get("elements"):
                    raise ValueError("пустой ответ")
                return j
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                last = e
                if isinstance(e, urllib.error.HTTPError):
                    e = f"{e} {e.read()[:300].decode('utf-8', 'replace')}"
                print(url, "ошибка:", e)
        time.sleep(30 * (attempt + 1))
    sys.exit(f"Overpass недоступен: {last}")


def line(el):
    return LineString([(p["lon"], p["lat"]) for p in el.get("geometry", [])])


def km2(poly):
    """Площадь полигона в км² (приближённо, для широт Кавказа)."""
    lat = poly.centroid.y
    return poly.area * 111.32 ** 2 * math.cos(math.radians(lat))


def rnd(obj):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(obj[0], 4), round(obj[1], 4)]
        return [rnd(o) for o in obj]
    return obj


def feature(geom, **props):
    g = mapping(geom)
    return {"type": "Feature", "properties": {k: v for k, v in props.items() if v},
            "geometry": {"type": g["type"], "coordinates": rnd(g["coordinates"])}}


def merged(lines):
    m = linemerge(MultiLineString(lines)) if len(lines) > 1 else lines[0]
    return m.simplify(TOL, preserve_topology=False)


def main():
    els = []
    for i, q in enumerate(QUERIES):
        part = overpass(q, nonempty=(i == 0))["elements"]
        if i == 0 and not part:
            sys.exit("Граница республики не найдена (RU-KC)")
        print(len(part), "объектов:", q[len(HEAD):][:80])
        els += part
        time.sleep(5)
    feats = []

    # 1) граница
    rel = next((e for e in els if e["type"] == "relation"), None)
    if not rel:
        sys.exit("Граница республики не найдена")
    outer = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
             for m in rel["members"] if m["type"] == "way" and m.get("role") in ("outer", "")
             and len(m.get("geometry") or []) > 1]
    border = unary_union(list(polygonize(linemerge(outer))))
    if border.is_empty:
        sys.exit("Не удалось собрать полигон границы")
    feats.append(feature(border.simplify(TOL), kind="boundary", name=NAME))
    clip = border.buffer(0.01)

    rivers, roads = defaultdict(list), defaultdict(list)
    places, lakes = [], []
    for e in els:
        t = e.get("tags", {})
        if e["type"] == "node":
            if e.get("lat") is not None and t.get("name") and border.contains(Point(e["lon"], e["lat"])):
                places.append(feature(Point(e["lon"], e["lat"]), kind="place",
                                      name=t.get("name"), place=t.get("place")))
            continue
        if e["type"] != "way" or len(e.get("geometry") or []) < 2:
            continue
        if t.get("waterway") == "river":
            rivers[t.get("name", "")].append(line(e))
        elif "highway" in t:
            roads[(t.get("ref", ""), t.get("name", "") if not t.get("ref") else "", t["highway"])].append(line(e))
        elif t.get("natural") == "water":
            pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
            if len(pts) >= 4 and pts[0] == pts[-1]:
                poly = Polygon(pts)
                if poly.is_valid and km2(poly) >= MIN_LAKE_KM2 and border.intersects(poly):
                    lakes.append(feature(poly.simplify(TOL / 4), kind="water", name=t.get("name")))

    for name, ls in rivers.items():
        g = merged(ls).intersection(clip)
        if not g.is_empty:
            feats.append(feature(g, kind="river", name=name))
    for (ref, name, hw), ls in roads.items():
        g = merged(ls).intersection(clip)
        if not g.is_empty:
            feats.append(feature(g, kind="road", name=name, ref=ref, highway=hw))
    feats += lakes + places

    os.makedirs(ROOT, exist_ok=True)
    out = json.dumps({"type": "FeatureCollection", "features": feats},
                     ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(ROOT, "kchr-osm.geojson"), "w", encoding="utf-8") as f:
        f.write(out)
    with open(os.path.join(ROOT, "OSM-ATTRIBUTION.txt"), "w", encoding="utf-8") as f:
        f.write("© участники OpenStreetMap, ODbL\n"
                "https://www.openstreetmap.org/copyright\n"
                "Данные: data/kchr-osm.geojson, выгрузка через Overpass API, геометрия упрощена.\n")
    kinds = defaultdict(int)
    for ft in feats:
        kinds[ft["properties"]["kind"]] += 1
    size = len(out.encode())
    print("объекты:", dict(kinds), "размер:", size, "байт")
    if size > MAX_BYTES:
        print("ВНИМАНИЕ: файл больше 1,5 МБ")


if __name__ == "__main__":
    main()
