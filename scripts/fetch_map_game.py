"""Данные для игры «Собери карту республики» (map-game.html): data/kchr-map-game.geojson.

Районы и городские округа, вершины, перевалы, озёра, водопады, реки и населённые пункты из OpenStreetMap.
Соседние районы упрощаются вместе, поэтому их границы совпадают без щелей.
Данные © участники OpenStreetMap, ODbL.
"""
import json, os
from collections import defaultdict

import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import polygonize, unary_union

from fetch_osm import BBOX, HEAD, REL, ROOT, feature, km2, line, merged, overpass

TOL = 0.004  # около 350 м
ARKHYZ = "(43.655,41.42,43.705,41.50)"
WIDE = "(43.0,40.9,44.65,43.35)"  # республика и Кавказские Минеральные Воды
QUERIES = {
    "border": f"{HEAD}{REL};out geom;",
    "areas": f'{HEAD}rel["boundary"="administrative"]["admin_level"="6"]{BBOX};out geom;',
    "nodes": f'{HEAD}(node["natural"~"^(peak|saddle|volcano)$"]["name"]{BBOX};node["mountain_pass"="yes"]["name"]{BBOX};'
             f'node["waterway"="waterfall"]["name"]{BBOX};node["place"~"^(city|town|village|hamlet)$"]{BBOX};);out;',
    "rivers": f'{HEAD}way["waterway"="river"]["name"]{BBOX};out geom;',
    "canals": f'{HEAD}way["waterway"="canal"]["name"="Большой Ставропольский канал"]{BBOX};out geom;',
    # тракт Зеленчукской ГЭС-ГАЭС: каналы, тоннели и напорные трубы между Большим Зеленчуком и Кубанью
    "zges": f'{HEAD}(way["waterway"~"^(canal|ditch|drain|pressurised|tunnel)$"](43.62,41.4,43.9,41.95);way["man_made"="pipeline"]["substance"~"water"](43.62,41.4,43.9,41.95);way["waterway"="dam"](43.62,41.4,43.9,41.95););out geom;',
    # крупный план Нижнего Архыза: храмы, городище, реки и дороги
    "arkhyz": f'{HEAD}(nwr["amenity"="place_of_worship"]{ARKHYZ};nwr["historic"]{ARKHYZ};nwr["tourism"]["name"]{ARKHYZ};nwr["building"="church"]{ARKHYZ};'
              f'way["waterway"~"^(river|stream)$"]{ARKHYZ};way["highway"~"^(primary|secondary|tertiary|unclassified|residential|track)$"]{ARKHYZ};);out geom;',
    "roads": f'{HEAD}way["highway"~"^(motorway|trunk|primary|secondary)$"]{WIDE};out geom;',
    "kmv": f'{HEAD}node["place"~"^(city|town)$"](43.8,42.65,44.3,43.35);out;',
    "kbr": f'{HEAD}node["place"~"^(city|town|village)$"](43.15,42.42,43.85,43.35);out;',
    "lakes": f'{HEAD}(way["natural"="water"]["name"]{BBOX};rel["natural"="water"]["name"]{BBOX};);out geom;',
}


def polygon(rel):
    """Контур отношения с дырами: внутри района может лежать чужой округ."""
    rings = {"outer": [], "inner": []}
    for m in rel["members"]:
        if m["type"] == "way" and len(m.get("geometry") or []) > 1:
            rings["inner" if m.get("role") == "inner" else "outer"].append(line(m))
    # unary_union разбивает линии в узлах, иначе замкнутые куски с общей точкой теряются
    build = lambda ls: unary_union(list(polygonize(unary_union(ls)))) if ls else Polygon()
    return build(rings["outer"]).difference(build(rings["inner"]))


def names(t):
    return {"name": t.get("name:ru") or t.get("name"), "krc": t.get("name:krc"), "wikidata": t.get("wikidata")}


def main():
    got = {k: overpass(q, nonempty=True)["elements"] for k, q in QUERIES.items()}
    border = polygon(got["border"][0])
    near = border.buffer(0.02)  # главные вершины стоят на самой границе
    feats, areas = [], []
    for e in got["areas"]:
        p = polygon(e)
        if not p.is_empty and p.intersection(border).area / p.area > 0.9:
            areas.append((e, p))
    shapes = shapely.coverage_simplify([p for _, p in areas], TOL)
    total = sum(km2(p) for _, p in areas)
    print("районов и округов:", len(areas), "площадь", round(total), "республика", round(km2(border)))
    for (e, p), s in zip(areas, shapes):
        feats.append(feature(s, kind="area", osm=e["id"], km2=round(km2(p)), **names(e["tags"])))
        print(" ", e["tags"].get("name"), "|", e["tags"].get("name:krc"), round(km2(p)), s.geom_type)

    for e in got["nodes"]:
        t, pt = e["tags"], Point(e["lon"], e["lat"])
        kind = "place" if "place" in t else "waterfall" if t.get("waterway") else "pass" if t.get("mountain_pass") or t.get("natural") == "saddle" else "peak"
        if (border if kind == "place" else near).contains(pt):
            feats.append(feature(pt, kind=kind, osm=e["id"], ele=t.get("ele"), place=t.get("place"), population=t.get("population"), **names(t)))

    rivers, tags = defaultdict(list), {}
    for e in got["rivers"]:
        rivers[e["tags"]["name"]].append(line(e))
        tags.setdefault(e["tags"]["name"], {}).update(e["tags"])
    for name, ls in rivers.items():
        g = merged(ls).intersection(near)
        if not g.is_empty and g.length > 0.05:
            feats.append(feature(g, kind="river", **names(tags[name])))
    roads = defaultdict(list)
    for e in got["roads"]:
        t = e["tags"]
        roads[(t["highway"].replace("motorway", "trunk"), t.get("ref") or "")].append(line(e))
    for (cls, ref), ls in sorted(roads.items()):
        g = merged(ls)
        print("  дорога:", cls, ref or "без номера", round(g.length, 3))
        feats.append(feature(g, kind="road", cls=cls, ref=ref))
    for e in got["kmv"]:
        t = e["tags"]
        print("  город:", t.get("name"), e["lon"], e["lat"], t.get("population"))
        feats.append(feature(Point(e["lon"], e["lat"]), kind="kmv", osm=e["id"], population=t.get("population"), **names(t)))
    for e in got["kbr"]:
        t = e["tags"]
        print("  КБР:", t.get("name"), t.get("name:krc"), e["lon"], e["lat"], t.get("population"))
        feats.append(feature(Point(e["lon"], e["lat"]), kind="kbr", osm=e["id"], population=t.get("population"), **names(t)))
    for e in got["arkhyz"]:
        t = e["tags"]
        if e["type"] == "way" and ("highway" in t or "waterway" in t):
            feats.append(feature(line(e), kind="arkhyz-" + ("road" if "highway" in t else "water"), osm=e["id"], cls=t.get("highway") or t.get("waterway"), name=t.get("name")))
            continue
        b = e.get("bounds") or {"minlon": e["lon"], "maxlon": e["lon"], "minlat": e["lat"], "maxlat": e["lat"]}
        pt = Point((b["minlon"] + b["maxlon"]) / 2, (b["minlat"] + b["maxlat"]) / 2)
        print("  архыз:", e["type"], e["id"], round(pt.x, 5), round(pt.y, 5), {k: v for k, v in t.items() if k in ("name", "historic", "tourism", "amenity", "building", "ruins", "start_date")})
        feats.append(feature(pt, kind="arkhyz-place", osm=e["id"], name=t.get("name")))
    # Большой Ставропольский канал в OSM разбит на куски и тоннели
    ls = [line(e) for e in got["canals"]]
    if ls:
        feats.append(feature(merged(ls).intersection(near), kind="river", name="Большой Ставропольский канал"))
    for e in got["zges"]:
        t = e["tags"]
        feats.append(feature(line(e), kind="zges", osm=e["id"], cls=t.get("waterway") or t.get("man_made"), tunnel=t.get("tunnel"), name=t.get("name")))
    for e in got["lakes"]:
        if e["type"] == "way":
            pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
            p = Polygon(pts) if len(pts) > 3 and pts[0] == pts[-1] else Polygon()
        else:
            p = polygon(e)
        if not p.is_empty and p.is_valid and border.contains(p.centroid):
            feats.append(feature(p.centroid, kind="lake", osm=e["id"], ha=round(km2(p) * 100, 1), ele=e["tags"].get("ele"), **names(e["tags"])))

    with open(os.path.join(ROOT, "kchr-map-game.geojson"), "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "attribution": "© участники OpenStreetMap, ODbL", "features": feats}, f, ensure_ascii=False, separators=(",", ":"))
    kinds = defaultdict(int)
    for x in feats:
        kinds[x["properties"]["kind"]] += 1
    print(dict(kinds))


if __name__ == "__main__":
    main()
