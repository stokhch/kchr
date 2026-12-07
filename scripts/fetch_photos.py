"""Скачивает свободные фото Карачаево-Черкесии с Wikimedia Commons.

Для каждого слота ищет файлы, берёт первый со свободной лицензией
(CC0, Public domain, CC BY, CC BY-SA), сохраняет превью 1280 px
в photos/<slot>.jpg и записывает автора и лицензию в photos/credits.json.
"""
import html, json, os, re, sys, urllib.parse, urllib.request

SLOTS = {
    "dombay": "Dombay mountains",
    "arkhyz": "Arkhyz",
    "teberda": "Teberda",
    "cherkessk": "Cherkessk",
    "nature": "Elbrus north",
    "history": "Sentinsky temple",
    "falls": "Sofia waterfall Arkhyz",
    "lakes": "Baduk lakes",
    "ratan": "RATAN-600",
    "observatory": "BTA-6 telescope",
}
OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? \d)", re.I)
UA = {"User-Agent": "kchr-portal-photo-fetcher/1.0 (github.com/stokhch/kchr)"}
API = "https://commons.wikimedia.org/w/api.php"
OUT = os.path.join(os.path.dirname(__file__), "..", "photos")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def pick(query):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": 6, "gsrlimit": 20,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1280,
    })
    pages = json.loads(get(f"{API}?{q}")).get("query", {}).get("pages", {})
    for p in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = plain(md.get("LicenseShortName", {}).get("value"))
        if not OK.match(lic) or ii.get("width", 0) < 1000:
            continue
        return {
            "thumb": ii.get("thumburl") or ii["url"],
            "title": p["title"],
            "author": plain(md.get("Artist", {}).get("value")) or "автор не указан",
            "license": lic,
            "licenseUrl": md.get("LicenseUrl", {}).get("value", ""),
            "page": ii.get("descriptionurl", ""),
        }


def main():
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "credits.json")
    # Прежние подписи сохраняются: если слот не скачался, остаётся старое фото.
    try:
        with open(path, encoding="utf-8") as f:
            credits = json.load(f)
    except (OSError, ValueError):
        credits = {}
    fetched = 0
    for slot, query in SLOTS.items():
        try:
            c = pick(query)
        except Exception as e:  # сеть или API
            print(slot, "ошибка:", e)
            continue
        if not c:
            print(slot, "подходящих фото нет")
            continue
        try:
            data = get(c.pop("thumb"))
        except Exception as e:
            print(slot, "ошибка загрузки:", e)
            continue
        with open(os.path.join(OUT, f"{slot}.jpg"), "wb") as f:
            f.write(data)
        credits[slot] = c
        fetched += 1
        print(slot, c["title"], c["license"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(credits, f, ensure_ascii=False, indent=1)
    if not fetched:
        sys.exit("Не удалось скачать ни одного фото")


if __name__ == "__main__":
    main()
