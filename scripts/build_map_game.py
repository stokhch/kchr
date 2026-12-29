"""Собирает файлы игры map-game.html из данных OpenStreetMap и высот.

python scripts/build_map_game.py            → assets/map-data.js (контуры, реки, точки)
python scripts/build_map_game.py --relief   → ещё и assets/images/map_relief.webp и map_relief_big.webp (тени гор и снег)

Контуры: data/kchr-map-game.geojson (его обновляет scripts/fetch_map_game.py), © участники OpenStreetMap, ODbL.
Высоты: Terrain Tiles на AWS Open Data (Tilezen), в основе SRTM и GMTED.
Нужны shapely, а для рельефа numpy и pillow.
"""
import json, math, sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from shapely.geometry import MultiPolygon, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
LO0, LO1, LA0, LA1 = 40.60, 42.76, 43.13, 44.555  # рамка карты
K = math.cos(math.radians(43.85))
W = 1000
H = round(W * (LA1 - LA0) / ((LO1 - LO0) * K))

AREAS = {"Карачаевский район": "karachay", "Зеленчукский район": "zelenchuk", "Урупский район": "urup",
         "Малокарачаевский район": "malo", "Прикубанский район": "prikuban", "Усть-Джегутинский район": "dzheguta",
         "Хабезский район": "khabez", "Адыге-Хабльский район": "adyge", "Абазинский район": "abaza", "Ногайский район": "nogay",
         "Черкесский городской округ": "ck", "Карачаевский городской округ": "kch"}
RIVERS = {"Кубань": "kuban", "Теберда": "teberda", "Большой Зеленчук": "bz", "Малый Зеленчук": "mz", "Аксаут": "aksaut",
          "Маруха": "marukha", "Уруп": "urup", "Большая Лаба": "laba", "Подкумок": "podkumok", "Джегута": "dzheguta"}


def xy(lon, lat):
    return round((lon - LO0) / (LO1 - LO0) * W, 1), round((LA1 - lat) / (LA1 - LA0) * H, 1)


def path(lines, close=False):
    return "".join("M" + "L".join("%g %g" % xy(*p[:2]) for p in l) + ("Z" if close else "") for l in lines)


def load():
    feats = json.loads((ROOT / "data/kchr-map-game.geojson").read_text(encoding="utf-8"))["features"]
    areas, rivers = {}, {}
    for f in feats:
        p, name = f["properties"], f["properties"]["name"]
        if p["kind"] == "area":
            g = shape(f["geometry"]).buffer(0)
            # крошечные обрезки на стыках границ не нужны
            areas[AREAS[name]] = (MultiPolygon([q for q in getattr(g, "geoms", [g]) if q.area > 1e-4]), p["km2"])
        elif p["kind"] == "river" and name in RIVERS:
            rivers[RIVERS[name]] = shape(f["geometry"])
    return areas, rivers


def main():
    areas, rivers = load()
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
    text = "// Создано scripts/build_map_game.py. Данные © участники OpenStreetMap, ODbL. Руками не править.\nconst GEO=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "assets/map-data.js").write_text(text, encoding="utf-8")
    print("map-data.js", len(text), "байт, карта", W, "x", H)
    if "--relief" in sys.argv:
        relief(land)


def relief(land):
    import numpy as np
    from PIL import Image

    z, size = 11, 256
    n = size * 2 ** z
    px = lambda lon: (lon + 180) / 360 * n
    py = lambda lat: (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n
    x0, x1, y0, y1 = (int(v // size) for v in (px(LO0) - 4, px(LO1) + 4, py(LA1) - 4, py(LA0) + 4))

    def tile(t):
        with urlopen(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{t[0]}/{t[1]}.png", timeout=60) as r:
            a = np.asarray(Image.open(BytesIO(r.read())).convert("RGB")).astype(np.float32)
        return t, a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

    m = np.zeros(((y1 - y0 + 1) * size, (x1 - x0 + 1) * size), np.float32)
    with ThreadPoolExecutor(12) as pool:
        for (x, y), a in pool.map(tile, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]):
            m[(y - y0) * size:(y - y0 + 1) * size, (x - x0) * size:(x - x0 + 1) * size] = a

    for w, name, q in ((1200, "map_relief", 40), (2000, "map_relief_big", 28)):
        shade(m, land, x0, y0, w, name, q, px, py, size)


def shade(m, land, x0, y0, w, name, q, px, py, size):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    h = round(w * H / W)
    r = 2 if w < 1500 else 1  # высота усредняется по квадрату 5×5 или 3×3 точек
    c = np.cumsum(np.cumsum(np.pad(m, ((1, 0), (1, 0))), 0, dtype=np.float64), 1)
    yi = (py(np.linspace(LA1, LA0, h)) - y0 * size).astype(int)
    xi = (px(np.linspace(LO0, LO1, w)) - x0 * size).astype(int)
    g = lambda a, b: c[np.ix_(yi + a, xi + b)]
    e = ((g(r + 1, r + 1) - g(-r, r + 1) - g(r + 1, -r) + g(-r, -r)) / (2 * r + 1) ** 2).astype(np.float32)
    cell = (LO1 - LO0) * K * 111320 / w
    gy, gx = np.gradient(e * 1.9, cell)

    def sun(az, alt):
        a, b = math.radians(az), math.radians(alt)
        return (-gx * math.sin(a) * math.cos(b) + gy * math.cos(a) * math.cos(b) + math.sin(b)) / np.sqrt(gx ** 2 + gy ** 2 + 1) - math.sin(b)

    d = .7 * sun(315, 45) + .3 * sun(20, 50)
    dark = np.clip(-d * 1.2, 0, .58)
    white = np.maximum(np.clip(d * 1.3, 0, .5), np.clip((e - 2750) / 750, 0, 1) * .78 * (1 - dark * .9))
    alpha = 1 - (1 - white) * (1 - dark)
    k = np.where(alpha > .02, white * (1 - dark) / np.maximum(alpha, .02), 0)
    rgba = np.dstack([hi * k + lo * (1 - k) for hi, lo in ((255, 30), (253, 34), (246, 84))] + [alpha * 255])
    im = Image.fromarray(rgba.round().clip(0, 255).astype(np.uint8), "RGBA")
    mask = Image.new("L", (w, h))
    for part in getattr(land, "geoms", [land]):
        ImageDraw.Draw(mask).polygon([(x * w / W, y * w / W) for x, y in (xy(*p) for p in part.exterior.coords)], fill=255)
    im = Image.composite(im, Image.new("RGBA", (w, h)), mask.filter(ImageFilter.MaxFilter(5)))
    dst = ROOT / f"assets/images/{name}.webp"
    im.save(dst, quality=q, alpha_quality=q, method=6)
    print(dst.name, dst.stat().st_size, "байт")


if __name__ == "__main__":
    main()
