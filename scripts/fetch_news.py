"""Собирает заголовки новостей о Карачаево-Черкесии из открытых лент в data/news.json.

Сохраняются только заголовок, дата, источник и ссылка: тексты и фотографии остаются на сайтах изданий.
«Архыз 24» на своём сайте ленты не даёт и копировать материалы не разрешает, поэтому берётся
список видео с официального канала телекомпании на Rutube; ссылка ведёт на это видео.
Запускает .github/workflows/news.yml. Новый источник добавляется строкой в SOURCES.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path

# only: какие ссылки из ленты относятся к республике. note: пометка рядом с названием, если она нужна
# (например, для изданий из реестра иностранных агентов).
SOURCES = [
    *({"name": "День республики", "feed": f"https://denresp.ru/feed/?paged={page}", "only": r"^https://denresp\.ru/"}
      for page in (1, 2, 3)),
    {"name": "АБН24", "feed": "https://abnews.ru/rss/type/feed", "only": r"^https://abnews\.ru/skfo/news/kcr/"},
    {"name": "Архыз 24", "feed": "https://rutube.ru/api/video/person/539776/", "only": r"^https://rutube\.ru/video/",
     "kind": "rutube", "note": "видео"},
]
# Сюжеты новостей короче пяти с половиной минут, длиннее бывают передачи, фильмы и выпуски целиком.
MAX_STORY_SECONDS = 330
# Официоз узнаём по заголовку: рубрики изданий для этого не годятся. В ленте остаётся не больше
# OFFICIAL_PER_DAY таких новостей в день, на главную они не попадают.
OFFICIAL = re.compile(
    r"парламент|народн\w+ собрани|депутат|сенатор|полпред|министр|минэконом|правительств|темрезов|"
    r"\bглав[аыеуой]+ (кчр|карачаев|республик|район|администрац|город|черкесск)|\bмэр(а|у|ом|е|ия|ии|ию)?\b|администраци|заседани|совещани|"
    r"сесси\w+ .*созыв|извещени|личн\w+ при[её]м|поздравил|поблагодарил|росреестр|нацпроект|национальн\w+ проект|"
    r"дорожн\w+ карт|итог\w* работы|государственн\w+ услуг|скоординир|капитализаци|советник|единая россия",
    re.I)
# То, что касается жителей напрямую, показывается всегда, даже если источник официальный.
USEFUL = re.compile(
    r"отключ|подключат|выплат|пособи|пенси|льгот|тариф|перекр|эвакуац|перевозк|маршрут|\bдорог(а|и|у|е|ах|ам)?\b|"
    r"водоснабж|отоплен|погод|штормов|лавин|паводк|пожар|вакцин", re.I)
OFFICIAL_PER_DAY = 1
MOSCOW = timezone(timedelta(hours=3))
OUT = Path(__file__).resolve().parent.parent / "data" / "news.json"
KEEP_ITEMS, KEEP_DAYS, MAX_BYTES = 80, 30, 5_000_000
UA = {"User-Agent": "kchr-portal-news/1.0 (+https://stokhch.github.io/kchr/)"}


def read_rss(raw):
    """Заголовок, ссылка и дата каждой записи RSS."""
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("в ленте есть DOCTYPE")
    for node in ET.fromstring(raw.strip()).iter("item"):
        try:
            date = parsedate_to_datetime((node.findtext("pubDate") or "").strip())
        except (TypeError, ValueError):
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        yield unescape(node.findtext("title") or ""), (node.findtext("link") or "").strip(), date


def read_rutube(raw):
    """То же для списка видео канала на Rutube: только короткие сюжеты. Время там московское."""
    for v in json.loads(raw)["results"]:
        hidden = v.get("is_hidden") or v.get("is_deleted") or v.get("is_livestream")
        if hidden or not v.get("publication_ts") or not 0 < (v.get("duration") or 0) <= MAX_STORY_SECONDS:
            continue
        date = datetime.fromisoformat(v["publication_ts"])
        yield v["title"], v["video_url"], date if date.tzinfo else date.replace(tzinfo=MOSCOW)


def parse(raw, source, now):
    """Записи ленты, которые относятся к республике."""
    items = []
    for title, link, date in (read_rutube if source.get("kind") == "rutube" else read_rss)(raw):
        title = re.sub(r"\s+", " ", title).strip()
        if not title or not re.match(source["only"], link) or date > now + timedelta(hours=1):
            continue
        item = {
            "title": title,
            "url": link,
            "date": date.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": source["name"],
        }
        if source.get("note"):
            item["note"] = source["note"]
        items.append(item)
    return items


def is_official(title):
    return bool(OFFICIAL.search(title)) and not USEFUL.search(title)


def less_official(items):
    """Оставляет самые свежие официальные новости дня в пределах OFFICIAL_PER_DAY и помечает их."""
    kept, per_day = [], {}
    for item in items:
        item = {k: v for k, v in item.items() if k != "official"}
        if is_official(item["title"]):
            day = datetime.fromisoformat(item["date"].replace("Z", "+00:00")).astimezone(MOSCOW).date()
            per_day[day] = per_day.get(day, 0) + 1
            if per_day[day] > OFFICIAL_PER_DAY:
                continue
            item["official"] = True
        kept.append(item)
    return kept


def merge(old, new, now):
    """Свежая запись заменяет старую с той же ссылкой; старше KEEP_DAYS не хранятся."""
    since = (now - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    by_url = {i["url"]: i for i in old + new if i["date"] >= since}
    return less_official(sorted(by_url.values(), key=lambda i: (i["date"], i["url"]), reverse=True))[:KEEP_ITEMS]


def main():
    now = datetime.now(timezone.utc)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    new, failed = [], 0
    for source in SOURCES:
        try:
            with urllib.request.urlopen(urllib.request.Request(source["feed"], headers=UA), timeout=40) as r:
                items = parse(r.read(MAX_BYTES), source, now)
            print(f"{source['name']}: {len(items)}")
            new += items
        except Exception as e:  # недоступное издание не мешает остальным
            failed += 1
            print(f"::warning::{source['name']}: {type(e).__name__}: {e}")
    if failed == len(SOURCES):
        sys.exit("Ни одна лента не открылась, прежние новости сохранены")
    rows = ",\n".join(json.dumps(i, ensure_ascii=False) for i in merge(old, new, now))
    OUT.write_text(f"[\n{rows}\n]\n", encoding="utf-8")


if __name__ == "__main__":
    main()
