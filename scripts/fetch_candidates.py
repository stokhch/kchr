"""Разово скачивает кандидатов фото для одного места в photos/candidates/.

Берёт только свободные JPEG шириной от 1000 px, пропускает транспорт,
портреты, гербы и т. п. Основные слоты в photos/ не трогает.
Запуск: python scripts/fetch_candidates.py cherkessk
"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from fetch_photos import API, OK, get, plain  # noqa: E402
import urllib.parse

QUERIES = {
    "cherkessk": [
        'incategory:"Cherkessk"',
        'incategory:"Buildings_in_Cherkessk"',
        'incategory:"Mosques_in_Cherkessk"',
        'incategory:"Churches_in_Cherkessk"',
        "Cherkessk panorama",
        "Cherkessk Kuban",
        "Черкесск проспект Ленина",
        "Cherkessk mosque",
        "Черкесск",
    ],
    # Сначала геопоиск в радиусе 10 км от аула, затем текстовые запросы.
    "kyzylkala": [
        # Сначала геопоиск (10 км) вокруг аула, Усть-Джегуты и Красногорской.
        ("geo", "43.9125|42.024"), ("geo", "44.085|41.97"), ("geo", "43.95|41.98"),
        "Kyzyl-Kala Karachay-Cherkessia", "Кызыл-Кала Карачаево-Черкесия",
        "Гошаях", "Gošajah tower", "Gosayakh tower",
        "Krasnogorskaya Karachay-Cherkessia", "Красногорская Карачаево-Черкесия",
        "Dzheguta river", "Белая Гора Карачаево-Черкесия",
        "Ust-Dzheguta", "Усть-Джегута", "Kuban river Ust-Dzheguta",
        'incategory:"Ust-Dzhegutinsky_District"',
    ],
    "uchkulan": [
        ("geo", "43.455|42.087"),
        "Uchkulan", "Учкулан", 'incategory:"Uchkulan"', "Uchkulan Karachay-Cherkessia",
    ],
    "khurzuk": [
        ("geo", "43.43|42.17"),
        "Khurzuk", "Хурзук", 'incategory:"Khurzuk"', "Мамия-Кала", "Ullukam", "Уллукам",
    ],
}
LIMITS = {"kyzylkala": 10, "uchkulan": 10, "khurzuk": 10}
SKIP = re.compile(
    r"trolley|tram|bus|car\b|train|locomot|ЗиУ|ЛиАЗ|ПАЗ|КАвЗ|НефАЗ|МАЗ|ГАЗ|ВАЗ|"
    r"троллейб|автобус|трамва|маршрут|поезд|portrait|портрет|coat of arms|герб|flag|флаг|"
    r"map|карта|logo|stamp|марка|marka|coin|монет|"
    r"Karakalpak|Uzbek|Kyzyl Qala|Kyzyk|Tuva|Тыва|Кызыл с",
    re.I,
)
LIMIT = 8
OUT = os.path.join(os.path.dirname(__file__), "..", "photos", "candidates")


def search(query):
    base = {"action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1280}
    if isinstance(query, tuple):  # ("geo", "lat|lon"): файлы с координатами рядом
        base.update({"generator": "geosearch", "ggscoord": query[1],
                     "ggsradius": 10000, "ggsnamespace": 6, "ggslimit": 100,
                     "ggsprimary": "all"})
    else:
        base.update({"generator": "search", "gsrsearch": f"filetype:bitmap {query}",
                     "gsrnamespace": 6, "gsrlimit": 50})
    q = urllib.parse.urlencode(base)
    pages = json.loads(get(f"{API}?{q}")).get("query", {}).get("pages", {})
    return sorted(pages.values(), key=lambda p: p.get("index", 999))


def main(place):
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):  # прежние кандидаты этого места заменяются
        if re.fullmatch(rf"{place}-\d+\.jpg", f):
            os.remove(os.path.join(OUT, f))
    limit = LIMITS.get(place, LIMIT)
    found, seen = [], set()
    for query in QUERIES[place]:
        try:
            pages = search(query)
        except Exception as e:
            print(query, "ошибка:", e)
            continue
        print(query, "→", len(pages), "файлов")
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            md = ii.get("extmetadata", {})
            lic = plain(md.get("LicenseShortName", {}).get("value"))
            t = p["title"]
            if t in seen or SKIP.search(t) or ii.get("mime") != "image/jpeg" \
                    or not OK.match(lic) or ii.get("width", 0) < 1000:
                continue
            seen.add(t)
            found.append({
                "thumb": ii.get("thumburl") or ii["url"],
                "title": t,
                "author": plain(md.get("Artist", {}).get("value")) or "автор не указан",
                "license": lic,
                "licenseUrl": md.get("LicenseUrl", {}).get("value", ""),
                "page": ii.get("descriptionurl", ""),
                "width": ii.get("width"),
                "height": ii.get("height"),
                "query": query if isinstance(query, str) else "geosearch " + query[1],
            })
            if len(found) >= limit:
                break
        if len(found) >= limit:
            break
        time.sleep(1)
    credits = {}
    for i, c in enumerate(found, 1):
        name = f"{place}-{i}"
        time.sleep(2)
        try:
            data = get(c.pop("thumb"))
        except Exception as e:
            print(name, "ошибка загрузки:", e)
            continue
        with open(os.path.join(OUT, name + ".jpg"), "wb") as f:
            f.write(data)
        credits[name] = c
        print(name, c["title"], c["license"], c["width"])
    # cherkessk исторически пишет credits.json, остальные места — <место>-credits.json
    cname = "credits.json" if place == "cherkessk" else f"{place}-credits.json"
    with open(os.path.join(OUT, cname), "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=1)
    if not credits:
        sys.exit("Кандидатов не найдено")


GEOCODE = ['Бадукские озёра', 'Софийские озёра', 'Нижне-Архызское городище', 'Северный Зеленчукский храм', 'Сентинский храм', 'Шоанинский храм', 'Большой азимутальный телескоп', 'РАТАН-600', 'Лик Христа Архыз', 'Лесо-Кяфарское городище', 'Озеро Любви Архыз', 'Казачий водопад Архыз', 'Семицветное озеро', 'Дуккинские озёра', 'Софийский водопад', 'пик Динника', 'Мусса-Ачитара', 'Алибекский ледник', 'Турье озеро Домбай', 'Чучхурский водопад', 'Суфруджинский водопад', 'Муруджинские озёра', 'водопад Шумка Теберда', 'Джамагат', 'Туманлы-Кёль', 'Медовые водопады', 'Эльбрус', 'Домбай-Ульген', 'Красногорская крепость', 'Мамия-Кала', 'Гоначхир', 'Кара-Кёль Теберда', 'Карачаевск', 'Теберда', 'Домбай', 'Архыз', 'Зеленчукская', 'Хабез', 'Усть-Джегута', 'Черкесск', 'Кызыл-Кала', 'Учкекен']


def geocode():
    """Координаты сёл из Nominatim (OSM) в photos/candidates/coords.json."""
    import urllib.request
    out = {}
    for q in GEOCODE:
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
            {"q": q, "format": "jsonv2", "limit": 3, "accept-language": "ru"})
        req = urllib.request.Request(url, headers={"User-Agent": "kchr-portal/1.0 (github.com/stokhch/kchr)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out[q] = [{k: x.get(k) for k in ("lat", "lon", "display_name", "type", "osm_type", "osm_id")}
                          for x in json.loads(r.read())]
        except Exception as e:
            out[q] = str(e)
        print(q, out[q])
        time.sleep(1.5)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "coords.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


ROUTES = {"ustdzheguta-kyzylkala": ((44.092, 41.973), (43.9125, 42.024)),
          "kyzylkala-bermamyt": ((43.9125, 42.024), (43.75, 42.47)),
          "foot:kyzylkala-bermamyt": ((43.9125, 42.024), (43.7048, 42.4412)),
          "bike:kyzylkala-bermamyt": ((43.9125, 42.024), (43.7048, 42.4412)),
          "cherkessk-kislovodsk": ((44.226, 42.046), (43.905, 42.716)),
          "cherkessk-essentuki": ((44.226, 42.046), (44.044, 42.860)),
          "cherkessk-pyatigorsk": ((44.226, 42.046), (44.049, 43.059)),
          "cherkessk-zheleznovodsk": ((44.226, 42.046), (44.140, 43.020)),
          "cherkessk-lermontov": ((44.226, 42.046), (44.105, 42.973)),
          "cherkessk-minvody": ((44.226, 42.046), (44.210, 43.135))}


def route():
    """Маршрут по дорогам OSM (OSRM) в photos/candidates/routes.json."""
    import urllib.request
    out = {}
    for name, ((la0, lo0), (la1, lo1)) in ROUTES.items():
        prof = name.split(":")[0] if ":" in name else ""
        base = (f"https://routing.openstreetmap.de/routed-{prof}/route/v1/driving/" if prof
                else "https://router.project-osrm.org/route/v1/driving/")
        url = (f"{base}{lo0},{la0};{lo1},{la1}"
               "?overview=full&geometries=geojson&steps=true")
        req = urllib.request.Request(url, headers={"User-Agent": "kchr-portal/1.0 (github.com/stokhch/kchr)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read())
            rt = d["routes"][0]
            roads = []
            for leg in rt["legs"]:
                for st in leg["steps"]:
                    n = (st.get("ref") or "") + " " + (st.get("name") or "")
                    if n.strip() and (not roads or roads[-1][0] != n.strip()):
                        roads.append([n.strip(), round(st["distance"])])
            out[name] = {"distance_m": rt["distance"], "duration_s": rt["duration"],
                         "coords": rt["geometry"]["coordinates"], "roads": roads}
        except Exception as e:
            out[name] = str(e)
        print(name, str(out[name])[:300])
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "routes.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "cherkessk"
    geocode() if arg == "coords" else route() if arg == "route" else main(arg)
