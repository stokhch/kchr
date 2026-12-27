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
    # Башня у Кызыл-Калы: под разными названиями и по номеру памятника.
    "goshayakh": [
        "Гошаях", "Гошаях-Кала", "Гошаях-Къала", "Goshayakh", "Goshayah", "Goshajakh",
        "Джегута-Кестане", "intitle:Кызыл-Кала", "intitle:Кызыл-Калинская",
        "intitle:Джегута башня", "intitle:Dzheguta tower", "Каларты-Кулак",
        'incategory:"Towers_in_Karachay-Cherkessia"',
    ],
    # Окрестности Кызыл-Калы; Openverse добавляет снимки с Flickr и других сайтов.
    "kyzylkala-around": [
        ("openverse", "Гумбаши"), ("openverse", "Gumbashi"),
        ("geo", "43.8512|42.1438"), ("geo", "43.9714|42.0403"),
    ],
    # Замена слабых снимков на портале: по несколько вариантов на каждое место.
    "better": [
        "Dombay Mountain", 'incategory:"Dombay"', "Домбай Белалакая", "Домбай панорама", "Домбай-Ульген",
        "Алибек ледник", "Турье озеро Домбай", "Медовые водопады", "Гумбаши", "Бермамыт",
        "Теберда долина", "Teberda valley", "Бадукские озёра", "Озеро Кара-Кёль Теберда", "Водопад Шумка Теберда",
        "Зелёный остров Черкесск", "Черкесск мечеть", "Никольский собор Черкесск", "RATAN-600", "БТА телескоп",
        "BTA-6 telescope", "Сентинский храм", "Elbrus north side", "Архыз горы",
        "Ярошенко Эльбрус", "Yaroshenko Teberda", "Ярошенко храм", "карачаевский танец", "lezginka", "Caucasus folk dance",
    ],
    "better2": [
        "Yaroshenko Elbrus", "Ярошенко Тебердинское озеро", "Nikolai Yaroshenko Caucasus", "Ярошенко Забытый храм",
        "Озеро Каракёль Теберда", "Водопад Шумка", "Алибекский ледник", "Турье озеро",
        "Karachay dance", "lezginka dance", "Черкесск парк Зелёный остров", "Cherkessk mosque", "РАТАН-600", "Сентинский храм",
    ],
    "better3": [
        ("cat", "Paintings by Nikolai Yaroshenko"), "Yaroshenko Шат-гора", "Yaroshenko Elbrus clouds", "Ярошенко Храм Архыз",
        ("cat", "Lezginka"), ("cat", "Dance in Karachay-Cherkessia"), "Лезгинка танец", "Горянка танец ансамбль Кавказ",
        ("cat", "Mosques in Karachay-Cherkessia"), "Мечеть Черкесск", ("cat", "Parks in Cherkessk"), "Парк Черкесск",
    ],
    "uchkulan": [
        ("geo", "43.455|42.087"),
        "Uchkulan", "Учкулан", 'incategory:"Uchkulan"', "Uchkulan Karachay-Cherkessia",
    ],
    "khurzuk": [
        ("geo", "43.43|42.17"),
        "Khurzuk", "Хурзук", 'incategory:"Khurzuk"', "Мамия-Кала", "Ullukam", "Уллукам",
    ],
    # Блюда карачаевской и балкарской кухни.
    "food": [
        "Хычин", "Хычины", "Khychin", "Khichin", "Khychiny Caucasus", "Hıçın",
        "Karachay cuisine", "Balkar cuisine", "карачаевская кухня", "балкарская кухня",
        "Айран Кавказ", "Ayran glass", "kefir grains", "Шорпа", "Shorpa", "Шашлык Домбай",
        "шашлык баранина", "Lokum fried dough", "Баурсак", "Boortsog", "Калмыцкий чай",
        "Caucasus cheese market", "Адыгейский сыр", "Boza drink", "cornbread mchadi",
    ],
}
LIMITS = {"food": 60, "better": 130, "better2": 60, "better3": 70, "kyzylkala-around": 20, "kyzylkala": 10, "goshayakh": 20, "uchkulan": 10, "khurzuk": 10}
PER_QUERY = {"food": 5, "better": 6, "better2": 5, "better3": 12, "kyzylkala-around": 9}  # чтобы один запрос не занял все места
SKIP = re.compile(
    r"trolley|tram|bus|car\b|train|locomot|ЗиУ|ЛиАЗ|ПАЗ|КАвЗ|НефАЗ|МАЗ|ГАЗ|ВАЗ|"
    r"троллейб|автобус|трамва|маршрут|поезд|portrait|портрет|coat of arms|герб|flag|флаг|"
    r"View of Earth|Мамия|Красногорск|Каракалпак|Обелиск|Братская|map|карта|logo|stamp|марка|marka|coin|монет|"
    r"Karakalpak|Uzbek|Kyzyl Qala|Kyzyk|Tuva|Тыва|Кызыл с",
    re.I,
)
LIMIT = 8
OUT = os.path.join(os.path.dirname(__file__), "..", "photos", "candidates")


def wikimedia_thumb(url):
    """Оригиналы Wikimedia отдаёт с жёстким лимитом, поэтому берём уменьшенную копию."""
    if "upload.wikimedia.org" not in url:
        return url
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{url.rsplit('/', 1)[1]}?width=1280"


def openverse(query):
    """Поиск в Openverse; ответ приведён к виду страниц Commons."""
    q = urllib.parse.urlencode({"q": query, "license": "by,by-sa,cc0,pdm", "page_size": 20})
    pages = []
    for x in json.loads(get(f"https://api.openverse.org/v1/images/?{q}", tries=1)).get("results", []):
        code, ver = x["license"], x.get("license_version") or ""
        lic = {"cc0": "CC0", "pdm": "Public domain"}.get(code, f"CC {code.upper()} {ver}")
        pages.append({"title": x.get("title") or x["id"], "imageinfo": [{
            "url": wikimedia_thumb(x["url"]), "mime": "image/jpeg", "width": x.get("width") or 0, "height": x.get("height"),
            "descriptionurl": x.get("foreign_landing_url", ""),
            "extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": x.get("creator") or ""},
                            "LicenseUrl": {"value": x.get("license_url") or ""}}}]})
    return pages


def search(query, limit=50):
    if isinstance(query, tuple) and query[0] == "openverse":
        return openverse(query[1])
    base = {"action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1280}
    if isinstance(query, tuple) and query[0] == "cat":  # ("cat", "имя"): файлы категории, без поиска
        base.update({"generator": "categorymembers", "gcmtitle": f"Category:{query[1]}",
                     "gcmtype": "file", "gcmlimit": limit})
    elif isinstance(query, tuple):  # ("geo", "lat|lon"): файлы с координатами рядом
        base.update({"generator": "geosearch", "ggscoord": query[1],
                     "ggsradius": 10000, "ggsnamespace": 6, "ggslimit": 100,
                     "ggsprimary": "all"})
    else:
        base.update({"generator": "search", "gsrsearch": f"filetype:bitmap {query}",
                     "gsrnamespace": 6, "gsrlimit": limit})
    q = urllib.parse.urlencode(base)
    for wait in (5, 15, 30, 0):  # перегруженный поиск отвечает кодом 200 с полем error
        d = json.loads(get(f"{API}?{q}"))
        if "error" not in d or not wait:
            break
        print("  API:", d["error"].get("code"), f"повтор через {wait} с")
        time.sleep(wait)
    pages = d.get("query", {}).get("pages", {})
    return sorted(pages.values(), key=lambda p: p.get("index", 999))


def main(place):
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):  # прежние кандидаты этого места заменяются
        if re.fullmatch(rf"{place}-\d+\.jpg", f):
            os.remove(os.path.join(OUT, f))
    limit = LIMITS.get(place, LIMIT)
    found, seen = [], set()
    start = time.time()
    for query in QUERIES[place]:
        if time.time() - start > 360:  # сервер лимитирует запросы: оставляем время на скачивание
            print("Поиск остановлен по времени на запросе", query)
            break
        try:
            pages = search(query)
        except Exception as e:
            print(query, "ошибка:", e)
            continue
        print(query, "→", len(pages), "файлов")
        per_query = 0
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
                "query": query if isinstance(query, str) else " ".join(query),
            })
            per_query += 1
            if len(found) >= limit or per_query >= PER_QUERY.get(place, limit):
                break
        if len(found) >= limit:
            break
        time.sleep(1)
    # cherkessk исторически пишет credits.json, остальные места — <место>-credits.json
    credits = {}
    for i, c in enumerate(found, 1):
        name = f"{place}-{i}"
        time.sleep(2)
        try:
            data = get(c.pop("thumb"), tries=2)
        except Exception as e:
            print(name, "ошибка загрузки:", e)
            continue
        with open(os.path.join(OUT, name + ".jpg"), "wb") as f:
            f.write(data)
        credits[name] = c
        print(name, c["title"], c["license"], c["width"])
        cname = "credits.json" if place == "cherkessk" else f"{place}-credits.json"
        with open(os.path.join(OUT, cname), "w", encoding="utf-8") as f:
            json.dump(credits, f, ensure_ascii=False, indent=1)
    if not credits:
        sys.exit("Кандидатов не найдено")


# Животные и растения: для каждого вида до трёх кандидатов. Латинские названия дают самый точный поиск.
SPECIES = {
    "tur": ["Capra caucasica", "West Caucasian tur"],
    "zubr": [("cat", "Bison bonasus"), "Bison bonasus"],
    "serna": ["Rupicapra rupicapra caucasica", "Серна Домбай", "Rupicapra rupicapra"],
    "bear": ["Ursus arctos meridionalis", "Ursus arctos Caucasus", "Ursus arctos"],
    "deer": ["Cervus elaphus maral", "Cervus elaphus Caucasus"],
    "wolf": ["Canis lupus lupus", "Eurasian wolf"],
    "ular": ["Tetraogallus caucasicus", "Caucasian snowcock"],
    "grouse": ["Lyrurus mlokosiewiczi", "Tetrao mlokosiewiczi"],
    "eagle": ["Aquila chrysaetos flight", "Aquila chrysaetos"],
    "bearded": ["Gypaetus barbatus flight", "Gypaetus barbatus"],
    "trout": ["Salmo trutta fario", "Bachforelle", "brown trout river"],
    "viper": ["Vipera dinniki", "Vipera kaznakovi"],
    "rhodo": ["Rhododendron caucasicum", "Рододендрон кавказский"],
    "azalea": ["Rhododendron luteum Caucasus", "Rhododendron luteum"],
    "fir": ["Abies nordmanniana Caucasus", "Abies nordmanniana Dombay", "Abies nordmanniana"],
    "pine": ["Сосна Теберда", "Pinus sylvestris hamata", "Teberda pine forest"],
    "birch": ["Betula litwinowii", "Береза Домбай", "Березы Теберда"],
    "beech": ["Fagus orientalis"],
    "seabuck": ["Hippophae rhamnoides Caucasus", "Hippophae rhamnoides"],
    "garlic": ["Allium victorialis", "Allium ursinum"],
    "meadow": ["Teberda reserve flowers", "Архыз цветы", "Dombay alpine meadow"],
}


def species():
    """Кандидаты фото животных и растений: photos/candidates/sp-<вид>-N.jpg."""
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "sp-credits.json")
    credits = {}
    if os.path.exists(path):  # уже найденные виды не скачиваются заново
        with open(path, encoding="utf-8") as f:
            credits = json.load(f)
    for sp, queries in SPECIES.items():
        if f"sp-{sp}-1" in credits:
            continue
        n = 0
        seen = set()
        for query in queries:
            try:
                # Короткая выдача: на длинную API отдаёт сведения не о всех файлах.
                pages = search(query, 15)
            except Exception as e:
                print(query, "ошибка:", e)
                continue
            print(query, "→", len(pages), "файлов")
            for p in pages:
                ii = (p.get("imageinfo") or [{}])[0]
                md = ii.get("extmetadata", {})
                lic = plain(md.get("LicenseShortName", {}).get("value"))
                if n >= (8 if isinstance(query, tuple) else 3) or p["title"] in seen or ii.get("mime") != "image/jpeg" \
                        or not OK.match(lic) or ii.get("width", 0) < 1000:
                    continue
                seen.add(p["title"])
                time.sleep(1.5)
                try:
                    data = get(ii.get("thumburl") or ii["url"])
                except Exception as e:
                    print(sp, "ошибка загрузки:", e)
                    continue
                n += 1
                name = f"sp-{sp}-{n}"
                with open(os.path.join(OUT, name + ".jpg"), "wb") as f:
                    f.write(data)
                credits[name] = {
                    "title": p["title"],
                    "author": plain(md.get("Artist", {}).get("value")) or "автор не указан",
                    "license": lic,
                    "licenseUrl": md.get("LicenseUrl", {}).get("value", ""),
                    "page": ii.get("descriptionurl", ""),
                    "description": plain(md.get("ImageDescription", {}).get("value"))[:300],
                }
                print(name, p["title"], lic)
            if n >= 3:
                break
            time.sleep(1)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=1)


# Растения игры (game.html): латинские имена с синонимами, первое считается основным.
FLORA = {
    "liliya": ["Lilium monadelphum"],
    "pervotsvet": ["Primula renifolia"],
    "pion-kavkazskiy": ["Paeonia caucasica", "Paeonia daurica coriifolia"],
    "krestovnik": ["Tephroseris caucasigena", "Senecio caucasigenus"],
    "muskari": ["Muscari coeruleum", "Pseudomuscari coeruleum"],
    "shafran-dolinnyy": ["Crocus vallicola"],
    "adonis": ["Adonis vernalis"],
    "yatryshnik": ["Orchis purpurea"],
    "pion-tonkolistnyy": ["Paeonia tenuifolia"],
    "proleska": ["Scilla siberica"],
    "podsnezhnik": ["Galanthus woronowii"],
    "ryabchik": ["Fritillaria latifolia"],
    "prostrel": ["Pulsatilla aurea", "Anemone aurea"],
    "molodilo": ["Sempervivum caucasicum"],
    "shafran-sharoyana": ["Crocus scharojanii"],
    "gorechavka": ["Gentiana septemfida"],
    "rododendron": ["Rhododendron caucasicum"],
    "tis": ["Taxus baccata"],
    "bereza-radde": ["Betula raddeana"],
}


def inaturalist(name, limit=6):
    """Снимки iNaturalist со свободной лицензией; вид подтверждён сообществом (research grade)."""
    q = urllib.parse.urlencode({"taxon_name": name, "quality_grade": "research", "photos": "true",
                                "photo_license": "cc0,cc-by,cc-by-sa", "order_by": "votes", "per_page": 30})
    out = []
    for o in json.loads(get(f"https://api.inaturalist.org/v1/observations?{q}", tries=3)).get("results", []):
        for ph in o.get("photos", [])[:2]:
            code = ph.get("license_code")
            if code not in ("cc0", "cc-by", "cc-by-sa"):
                continue
            out.append({
                "thumb": ph["url"].replace("/square.", "/large."), "title": f"iNaturalist {ph['id']}",
                "taxon": o["taxon"]["name"], "author": o["user"].get("name") or o["user"]["login"],
                "license": "CC0" if code == "cc0" else code.upper().replace("CC-", "CC ") + " 4.0",
                "licenseUrl": "https://creativecommons.org/" + ("publicdomain/zero/1.0/" if code == "cc0" else f"licenses/{code[3:]}/4.0/"),
                # Ссылка на снимок, а не на наблюдение: там карта с местом находки.
                "page": f"https://www.inaturalist.org/photos/{ph['id']}",
            })
    return out[:limit]


def commons(query, latin, limit=6):
    """Файлы Commons, у которых латинское имя стоит в названии, описании или категориях."""
    out = []
    for p in search(query, 20):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = plain(md.get("LicenseShortName", {}).get("value"))
        about = " ".join([p["title"], plain(md.get("ImageDescription", {}).get("value")), md.get("Categories", {}).get("value", "")])
        if latin.lower() not in about.lower() or ii.get("mime") != "image/jpeg" or not OK.match(lic) or ii.get("width", 0) < 800:
            continue
        out.append({
            "thumb": ii.get("thumburl") or ii["url"], "title": p["title"], "taxon": latin,
            "author": plain(md.get("Artist", {}).get("value")) or "автор не указан", "license": lic,
            "licenseUrl": md.get("LicenseUrl", {}).get("value", ""), "page": ii.get("descriptionurl", ""),
            "description": plain(md.get("ImageDescription", {}).get("value"))[:300],
        })
    return out[:limit]


def flora():
    """Кандидаты фото растений для игры: photos/candidates/fl-<вид>-N.jpg и fl-credits.json."""
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "fl-credits.json")
    credits = {}
    for key, names in FLORA.items():
        found = {}
        for latin in names:
            for source in (lambda: commons(("cat", latin), latin), lambda: commons(f'"{latin}"', latin), lambda: inaturalist(latin)):
                try:
                    for c in source():
                        found.setdefault(c["title"], c)
                except Exception as e:
                    print(latin, "ошибка:", e)
                time.sleep(1)
        print(key, "→", len(found))
        for n, c in enumerate(list(found.values())[:12], 1):
            time.sleep(1)
            try:
                data = get(c.pop("thumb"), tries=2)
            except Exception as e:
                print(key, "ошибка загрузки:", e)
                continue
            with open(os.path.join(OUT, f"fl-{key}-{n}.jpg"), "wb") as f:
                f.write(data)
            credits[f"fl-{key}-{n}"] = c
        with open(path, "w", encoding="utf-8") as f:
            json.dump(credits, f, ensure_ascii=False, indent=1)


GEOCODE = ["Кумыш, Карачаево-Черкесия", "Кумыш"]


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


ROUTES = {"kumysh-zelenchukskaya": ((43.8808, 41.8974), (43.855, 41.5854)),
          "bike:kumysh-zelenchukskaya": ((43.8808, 41.8974), (43.855, 41.5854)),
          "foot:kumysh-zelenchukskaya": ((43.8808, 41.8974), (43.855, 41.5854))}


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


# Файлы Commons, которые уже выбраны для портала: python scripts/fetch_candidates.py final
FINAL = {
    "c_alibek": "File:Турье озеро и ледник Алибек.jpg",
    "c_ratan2": "File:Ратан 600 - panoramio.jpg",
    "c_senty3": "File:Сентинский храм 2.jpg",
    "art_lake2": "File:Кавказ. Тебердинское озеро.jpg",
    "c_mamiya": "File:Башня боевая Мамия-Кала.jpg",
    "c_mamiya2": "File:Башня боевая Мамия-Кала 02.jpg",
    "c_kuban": "File:Река Кубань - panoramio.jpg",
    "c_jilysu": "File:Вид на Эльбрус (Урочище Джылы-Су) (2).jpg",
    "c_kr6": "File:Красногорская сторожевая крепость. Карачаево-Черкесия 11.jpg",
    "c_kr10": "File:Красногорская сторожевая крепость. Карачаево-Черкесия 03.jpg",
    "c_cherkessk": "File:Pobieda (Victory) Park Cherkessk.jpg",
    "c_arkhyz": "File:Arkhyz, mountains P5090146 2350.jpg",
    "c_dombay2": "File:Dombay peaks, Dombay-Ulgen and Dzhuguturlyuchat, Caucasus Mountains, Karachay-Cherkessia.jpg",
    "c_belalakaya": "File:Белалакая.jpg",
    "c_honey": "File:Medovyj vodopad 1.jpg",
    "c_ulgen": "File:Perspective of the Dombay-Ulgen gorge in the south-eastern direction.jpg",
    "c_gumbashi2": "File:06 На перевале Гумбаши.JPG",
    "c_baduk": "File:Бадукские озёра, третье озеро.JPG",
    "c_teberda2": "File:Teberda Valley, Karachay-Cherkessia.jpg",
    "c_elbrus": "File:Эльбрус с перевала Гумбаши.JPG",
    "c_aksaut": "File:Долина реки Аксаут.jpg"
}


def final():
    """Выбранные снимки шириной 1920 px: photos/candidates/final-<имя>.jpg и final-credits.json."""
    os.makedirs(OUT, exist_ok=True)
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "titles": "|".join(FINAL.values()),
                                "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1920})
    pages = {p["title"]: p["imageinfo"][0] for p in json.loads(get(f"{API}?{q}"))["query"]["pages"].values() if "imageinfo" in p}
    path = os.path.join(OUT, "final-credits.json")
    credits = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for name, title in FINAL.items():
        if name in credits:  # уже скачан
            continue
        ii = pages.get(title)
        if not ii:
            print(name, "не найден:", title)
            continue
        md = ii["extmetadata"]
        time.sleep(1.5)
        try:
            data = get(ii.get("thumburl") or ii["url"])
        except Exception as e:
            print(name, "ошибка загрузки:", e)
            continue
        with open(os.path.join(OUT, f"final-{name}.jpg"), "wb") as f:
            f.write(data)
        credits[name] = {"title": title, "author": plain(md.get("Artist", {}).get("value")) or "автор не указан",
                         "license": plain(md.get("LicenseShortName", {}).get("value")),
                         "licenseUrl": md.get("LicenseUrl", {}).get("value", ""), "page": ii.get("descriptionurl", "")}
        print(name, title, len(data) // 1024, "КБ")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "cherkessk"
    species() if arg == "species" else flora() if arg == "flora" else geocode() if arg == "coords" else route() if arg == "route" else final() if arg == "final" else main(arg)
