"""Собирает заголовки новостей о Карачаево-Черкесии из открытых RSS-лент в data/news.json.

Сохраняются только заголовок, дата, источник и ссылка: тексты и фотографии остаются на сайтах изданий.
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
    {"name": "День республики", "feed": "https://denresp.ru/feed/", "only": r"^https://denresp\.ru/"},
    {"name": "АБН24", "feed": "https://abnews.ru/rss/type/feed", "only": r"^https://abnews\.ru/skfo/news/kcr/"},
]
OUT = Path(__file__).resolve().parent.parent / "data" / "news.json"
KEEP_ITEMS, KEEP_DAYS, MAX_BYTES = 80, 30, 5_000_000
UA = {"User-Agent": "kchr-portal-news/1.0 (+https://stokhch.github.io/kchr/)"}


def parse(raw, source, now):
    """Записи ленты, которые относятся к республике."""
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("в ленте есть DOCTYPE")
    items = []
    for node in ET.fromstring(raw.strip()).iter("item"):
        title = re.sub(r"\s+", " ", unescape(node.findtext("title") or "")).strip()
        link = (node.findtext("link") or "").strip()
        try:
            date = parsedate_to_datetime((node.findtext("pubDate") or "").strip())
        except (TypeError, ValueError):
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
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


def merge(old, new, now):
    """Свежая запись заменяет старую с той же ссылкой; старше KEEP_DAYS не хранятся."""
    since = (now - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    by_url = {i["url"]: i for i in old + new if i["date"] >= since}
    return sorted(by_url.values(), key=lambda i: (i["date"], i["url"]), reverse=True)[:KEEP_ITEMS]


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
