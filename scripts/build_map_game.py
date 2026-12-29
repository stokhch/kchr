"""Собирает файлы игры map-game.html из данных OpenStreetMap и высот.

python scripts/build_map_game.py            → assets/map-data.js (контуры, реки, точки)
python scripts/build_map_game.py --relief   → ещё и assets/images/map_relief.webp, map_relief_big.webp и map_relief_arkhyz.webp (тени гор и снег)

Контуры: data/kchr-map-game.geojson (его обновляет scripts/fetch_map_game.py), © участники OpenStreetMap, ODbL.
Высоты: Terrain Tiles на AWS Open Data (Tilezen), в основе SRTM и GMTED.
Нужны shapely, а для рельефа numpy и pillow.
"""
import json, math, sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from shapely.geometry import LineString, MultiPolygon, box, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
LO0, LO1, LA0, LA1 = 40.60, 42.76, 43.13, 44.555  # рамка карты
K = math.cos(math.radians(43.85))
W = 1000
H = round(W * (LA1 - LA0) / ((LO1 - LO0) * K))
AO0, ALA1 = 41.464, 43.6952  # левый верхний угол крупного плана Нижнего Архыза
AO1 = AO0 + 0.028
ALA0 = ALA1 - (LA1 - LA0) * (AO1 - AO0) / (LO1 - LO0)  # пропорции те же, что у всей карты

AREAS = {"Карачаевский район": "karachay", "Зеленчукский район": "zelenchuk", "Урупский район": "urup",
         "Малокарачаевский район": "malo", "Прикубанский район": "prikuban", "Усть-Джегутинский район": "dzheguta",
         "Хабезский район": "khabez", "Адыге-Хабльский район": "adyge", "Абазинский район": "abaza", "Ногайский район": "nogay",
         "Черкесский городской округ": "ck", "Карачаевский городской округ": "kch"}
RIVERS = {"Кубань": "kuban", "Теберда": "teberda", "Большой Зеленчук": "bz", "Малый Зеленчук": "mz", "Аксаут": "aksaut",
          "Маруха": "marukha", "Уруп": "urup", "Большая Лаба": "laba", "Подкумок": "podkumok", "Джегута": "dzheguta", "Большой Ставропольский канал": "bsk"}
KMV = ("Минеральные Воды", "Железноводск", "Лермонтов", "Пятигорск", "Ессентуки", "Кисловодск")
KBR = ("Тырныауз", "Кёнделен", "Былым", "Верхний Баксан", "Эльбрус", "Терскол", "Хабаз", "Кичмалка", "Каменномостское")
ROADS = ("А-158", "А-155", "А-156", "А-157", "А-165", "Р-217", "07К-088", "91К-005", "91Н-052", "91Н-078")  # основные дороги республики и Кавминвод
# Тракт Зеленчукской ГЭС-ГАЭС с запада на восток: номера линий OSM от плотины на Большом Зеленчуке до станции на Кубани.
# Обводные каналы и вторые нитки труб, которые идут рядом, пропущены.
ZGES = (1213535569, 386489350, 386489348, 386489347, 386489346, 386489349, 386489345, 84200925, 302569319, 302569330, 387640067, 387640065,
        302569329, 302569321, 302569318, 302569328, 302569326, 302569323, 302569327, 302569331, 678922665, 678922666, 480840734, 387481534,
        387481533, 387481535, 480840733, 50534131, 302497910, 302497912, 50534520, 50534130, 302386280, 302386284, 302386282, 302628530, 302408388, 302386281)
SMALL = ("Учкулан", "Махар", "Гондарай")  # истоки Кубани, рисуются только на карте Карачая


def xy(lon, lat):
    return round((lon - LO0) / (LO1 - LO0) * W, 1), round((LA1 - lat) / (LA1 - LA0) * H, 1)


def near(lon, lat):
    """Точка на крупном плане Нижнего Архыза, та же сетка 1000 × 915."""
    return round((lon - AO0) / (AO1 - AO0) * W, 1), round((ALA1 - lat) / (ALA1 - ALA0) * H, 1)


def path(lines, close=False, to=xy):
    return "".join("M" + "L".join("%g %g" % to(*p[:2]) for p in l) + ("Z" if close else "") for l in lines)


def smooth(pts):
    """Срезает углы: координаты в данных округлены до 10 м, вблизи это видно."""
    for _ in range(2):
        cut = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            cut += [(ax * .75 + bx * .25, ay * .75 + by * .25), (ax * .25 + bx * .75, ay * .25 + by * .75)]
        pts = [*cut, pts[-1]]
    return pts


def load():
    feats = json.loads((ROOT / "data/kchr-map-game.geojson").read_text(encoding="utf-8"))["features"]
    areas, rivers, small, zges = {}, {}, [], {}
    arkhyz = {"river": [], "stream": [], "road": [], "track": []}
    frame = box(AO0, ALA0, AO1, ALA1).buffer(0.001)
    for f in feats:
        p, name = f["properties"], f["properties"].get("name")
        if p["kind"] == "area":
            g = shape(f["geometry"]).buffer(0)
            # крошечные обрезки на стыках границ не нужны
            areas[AREAS[name]] = (MultiPolygon([q for q in getattr(g, "geoms", [g]) if q.area > 1e-4]), p["km2"])
        elif p["kind"] == "river" and name in RIVERS:
            rivers[RIVERS[name]] = shape(f["geometry"])
        elif p["kind"] == "zges" and p["osm"] in ZGES:
            c = f["geometry"]["coordinates"]
            zges[p["osm"]] = c if c[0][0] <= c[-1][0] else c[::-1]
        elif p["kind"] == "river" and name in SMALL:
            g = shape(f["geometry"])
            small += [l.coords for l in getattr(g, "geoms", [g])]
        elif p["kind"] in ("arkhyz-water", "arkhyz-road"):
            g = shape(f["geometry"]).intersection(frame)
            key = p["cls"] if p["cls"] in arkhyz else "road"
            arkhyz[key] += [smooth(l.coords) for l in getattr(g, "geoms", [g]) if l.length > 0]
    rivers["zges"] = LineString([pt for i in ZGES for pt in zges[i]])
    return areas, rivers, arkhyz, small


def ways(land):
    """Основные дороги, города Кавминвод и селения Кабардино-Балкарии для карты Карачая."""
    feats = json.loads((ROOT / "data/kchr-map-game.geojson").read_text(encoding="utf-8"))["features"]
    zone = land.buffer(0.02).union(box(42.3, 43.85, 43.4, 44.4)).union(box(42.45, 43.2, 43.4, 43.9))
    lines, signs, towns, kbr = [], [], {}, {}
    for f in feats:
        p = f["properties"]
        if p["kind"] == "kmv" and p["name"] in KMV:
            towns[p["name"]] = xy(*f["geometry"]["coordinates"])
        if p["kind"] == "kbr" and p["name"] in KBR:
            kbr[p["name"]] = xy(*f["geometry"]["coordinates"])
        if p["kind"] != "road" or not (p.get("ref") in ROADS or (not p.get("ref") and p["cls"] != "secondary")):
            continue
        g = shape(f["geometry"]).intersection(zone).simplify(0.001)
        ls = [l for l in getattr(g, "geoms", [g]) if l.length > 0.003]
        lines += [l.coords for l in ls]
        if p.get("ref", "")[:1] in ("А", "Р") and ls:
            l = max(ls, key=lambda l: l.length)
            signs.append([p["ref"], l.length, [xy(*l.interpolate(k, normalized=True).coords[0]) for k in (.5, .35, .65, .2, .8)]])
    best = {r: at for r, n, at in sorted(signs, key=lambda s: s[1])}  # у дороги из двух кусков номер ставится на длинный
    return {"d": path(lines), "signs": best}, towns, kbr


def main():
    areas, rivers, arkhyz, small = load()
    land = unary_union([g for g, _ in areas.values()]).buffer(0.0006)
    out = {"w": W, "h": H, "frame": [LO0, LO1, LA0, LA1], "areas": {}, "rivers": {}}
    out["border"] = path([q.exterior.coords for q in getattr(land, "geoms", [land]) if q.area > 1e-3], True)
    for key, (g, km2) in areas.items():
        rings = [r.coords for q in g.geoms for r in (q.exterior, *q.interiors)]
        c = max(g.geoms, key=lambda q: q.area).representative_point()
        out["areas"][key] = {"d": path(rings, True), "km2": km2, "at": xy(c.x, c.y)}
    for key, g in rivers.items():
        g = g.intersection(land.buffer(0.004)).simplify(0.002)
        ls = [l for l in getattr(g, "geoms", [g]) if l.length > 0.004]
        long = max(ls, key=lambda l: l.length)
        mid = long.interpolate(0.5, normalized=True)
        out["rivers"][key] = {"d": path([l.coords for l in ls]), "at": xy(mid.x, mid.y)}
    # Главный Кавказский хребет: южная граница республики от стыка с Кабардино-Балкарией на запад
    ring = max(getattr(land, "geoms", [land]), key=lambda q: q.area).simplify(0.002).exterior.coords[:-1]
    e = min(range(len(ring)), key=lambda i: math.hypot(ring[i][0] - 42.387, ring[i][1] - 43.243))
    w = min(range(len(ring)), key=lambda i: math.hypot(ring[i][0] - 41.1, ring[i][1] - 43.4))
    out["ridge"] = path([min((ring[e:] + ring[:e])[:(w - e) % len(ring) + 1], (ring[w:] + ring[:w])[:(e - w) % len(ring) + 1], key=lambda c: max(p[1] for p in c))])
    out["small"] = path(small)
    out["roads"], out["kmv"], out["kbr"] = ways(land)
    out["arkhyz"] = {"frame": [AO0, AO1, ALA0, ALA1], **{k: path(v, to=near) for k, v in arkhyz.items()}}
    text = "// Создано scripts/build_map_game.py. Данные © участники OpenStreetMap, ODbL. Руками не править.\nconst GEO=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "assets/map-data.js").write_text(text, encoding="utf-8")
    print("map-data.js", len(text), "байт, карта", W, "x", H)
    if "--relief" in sys.argv:
        relief(land)


def heights(z, lo0, lo1, la0, la1):
    """Высоты из плиток масштаба z и пересчёт координат в точки этой сетки."""
    import numpy as np
    from PIL import Image

    size = 256
    n = size * 2 ** z
    px = lambda lon: (lon + 180) / 360 * n
    py = lambda lat: (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n
    x0, x1, y0, y1 = (int(v // size) for v in (px(lo0) - 4, px(lo1) + 4, py(la1) - 4, py(la0) + 4))

    def tile(t):
        with urlopen(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{t[0]}/{t[1]}.png", timeout=60) as r:
            a = np.asarray(Image.open(BytesIO(r.read())).convert("RGB")).astype(np.float32)
        return t, a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

    m = np.zeros(((y1 - y0 + 1) * size, (x1 - x0 + 1) * size), np.float32)
    with ThreadPoolExecutor(12) as pool:
        for (x, y), a in pool.map(tile, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]):
            m[(y - y0) * size:(y - y0 + 1) * size, (x - x0) * size:(x - x0 + 1) * size] = a

    return m, lambda lon: px(lon) - x0 * size, lambda lat: py(lat) - y0 * size


def relief(land):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    m, px, py = heights(11, LO0, LO1, LA0, LA1)
    for w, name, q in ((1200, "map_relief", 40), (2000, "map_relief_big", 28)):
        h = round(w * H / W)
        r = 2 if w < 1500 else 1  # высота усредняется по квадрату 5×5 или 3×3 точек
        c = np.cumsum(np.cumsum(np.pad(m, ((1, 0), (1, 0))), 0, dtype=np.float64), 1)
        yi = py(np.linspace(LA1, LA0, h)).astype(int)
        xi = px(np.linspace(LO0, LO1, w)).astype(int)
        g = lambda a, b: c[np.ix_(yi + a, xi + b)]
        e = ((g(r + 1, r + 1) - g(-r, r + 1) - g(r + 1, -r) + g(-r, -r)) / (2 * r + 1) ** 2).astype(np.float32)
        im = shade(e, (LO1 - LO0) * K * 111320 / w)
        mask = Image.new("L", (w, h))
        for part in getattr(land, "geoms", [land]):
            ImageDraw.Draw(mask).polygon([(x * w / W, y * w / W) for x, y in (xy(*p) for p in part.exterior.coords)], fill=255)
        save(Image.composite(im, Image.new("RGBA", (w, h)), mask.filter(ImageFilter.MaxFilter(5))), name, q)

    # крупный план: точек высоты мало, поэтому сетка растягивается плавно
    m, px, py = heights(14, AO0, AO1, ALA0, ALA1)
    w, h = 1000, H
    e = Image.fromarray(m).transform((w, h), Image.Transform.EXTENT, (float(px(AO0)), float(py(ALA1)), float(px(AO1)), float(py(ALA0))), Image.Resampling.BICUBIC)
    e = np.asarray(e)
    k = np.exp(-np.linspace(-2, 2, 25) ** 2)
    for axis in (0, 1):
        e = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 12, "edge"), k / k.sum(), "valid"), axis, e)
    save(shade(e, (AO1 - AO0) * K * 111320 / w, .55), "map_relief_arkhyz", 75)


def shade(e, cell, boost=1.9):
    import numpy as np
    from PIL import Image

    gy, gx = np.gradient(e * boost, cell)

    def sun(az, alt):
        a, b = math.radians(az), math.radians(alt)
        return (-gx * math.sin(a) * math.cos(b) + gy * math.cos(a) * math.cos(b) + math.sin(b)) / np.sqrt(gx ** 2 + gy ** 2 + 1) - math.sin(b)

    d = .7 * sun(315, 45) + .3 * sun(20, 50)
    dark = np.clip(-d * 1.2, 0, .58)
    white = np.maximum(np.clip(d * 1.3, 0, .5), np.clip((e - 2750) / 750, 0, 1) * .78 * (1 - dark * .9))
    alpha = 1 - (1 - white) * (1 - dark)
    k = np.where(alpha > .02, white * (1 - dark) / np.maximum(alpha, .02), 0)
    rgba = np.dstack([hi * k + lo * (1 - k) for hi, lo in ((255, 30), (253, 34), (246, 84))] + [alpha * 255])
    return Image.fromarray(rgba.round().clip(0, 255).astype(np.uint8), "RGBA")


def save(im, name, q):
    dst = ROOT / f"assets/images/{name}.webp"
    im.save(dst, quality=q, alpha_quality=q, method=6)
    print(dst.name, dst.stat().st_size, "байт")


if __name__ == "__main__":
    main()
