"""Служебные теги страниц и карта сайта.

Запуск из корня репозитория после добавления страницы: python scripts/site_meta.py
Добавляет в <head> иконку, канонический адрес, данные для превью в мессенджерах и общие эффекты,
в шапку страниц ссылку на поиск и пересобирает sitemap.xml. Повторный запуск безопасен.
"""
import html
import re
from pathlib import Path

SITE = "https://stokhch.github.io/kchr/"
IMAGE = "photos/dombay.jpg"
IMAGE_ALT = "Горы над Домбаем"
IMAGES = {"quiz.html": ("photos/quiz.jpg", "Викторина «Знаешь ли ты Карачай?»"),
          "game.html": ("photos/game.jpg", "Игра «Дорога на Минги-Тау»"),
          "english.html": ("photos/english.jpg", "Игра Road to Elbrus: английский в игре «три в ряд»"),
          "map-game.html": ("photos/map-game.jpg", "Игра «Собери карту республики»")}  # своя картинка для превью
ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- site-meta -->", "<!-- /site-meta -->"


def head_block(name, text):
    title = html.unescape(re.search(r"<title>(.*?)</title>", text, re.S)[1]).strip()
    description = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text)[1])
    url = SITE if name == "index.html" else SITE + name
    esc = lambda s: html.escape(s, quote=True)
    image, image_alt = IMAGES.get(name, (IMAGE, IMAGE_ALT))
    lines = [START]
    if name != "index.html":  # на главной иконка уже встроена
        lines += [
            '<link rel="icon" type="image/svg+xml" href="favicon.svg">',
            '<link rel="apple-touch-icon" href="favicon.png">',
        ]
    lines += [
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:type" content="{"website" if name in ("index.html", "search.html") else "article"}">',
        '<meta property="og:locale" content="ru_RU">',
        '<meta property="og:site_name" content="Карачаево-Черкесия: путеводитель">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(description)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{SITE}{image}">',
        f'<meta property="og:image:alt" content="{image_alt}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<link rel="stylesheet" href="assets/effects.css">',
        '<script src="assets/effects.js" defer></script>',
        END,
    ]
    return "\n".join(lines)


def main():
    urls = []
    for path in sorted(ROOT.glob("*.html")):
        name = path.name
        if name == "404.html":
            continue
        old = path.read_bytes().decode("utf-8")
        text = re.sub(re.escape(START) + ".*?" + re.escape(END) + "\n?", "", old, flags=re.S)
        text = text.replace("</head>", head_block(name, text) + "\n</head>", 1)
        if "search.html" not in re.search(r"<header.*?</header>", text, re.S)[0] and name != "search.html":
            text = text.replace("</header>", '<a href="search.html">Поиск</a></header>', 1)
        if text != old:
            path.write_bytes(text.encode("utf-8"))
            print("обновлена", name)
        urls.append(SITE if name == "index.html" else SITE + name)
    urls.remove(SITE + "search.html")
    urls.sort(key=lambda u: (u != SITE, u))
    body = "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n',
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
