"""Собирает заголовки новостей о Карачаево-Черкесии из открытых лент в data/news.json.

Сохраняются заголовок, дата, источник, ссылка и одно-два первых предложения анонса, который издание само
отдаёт в ленте: полные тексты и фотографии остаются на сайтах изданий.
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
# Официоз (заседания, совещания, встречи чиновников) в ленту не берём. Узнаём его по заголовку:
# рубрики изданий для этого не годятся.
OFFICIAL = re.compile(
    r"парламент|народн\w+ собрани|депутат|сенатор|полпред|министр|минэконом|правительств|темрезов|"
    r"\bглав[аыеуой]+ (кчр|карачаев|республик|район|администрац|город|черкесск)|\bмэр(а|у|ом|е|ия|ии|ию)?\b|администраци|заседани|совещани|"
    r"сесси\w+ .*созыв|извещени|личн\w+ при[её]м|поздравил|поблагодарил|росреестр|нацпроект|национальн\w+ проект|"
    r"дорожн\w+ карт|итог\w* работы|государственн\w+ услуг|скоординир|капитализаци|советник|единая россия",
    re.I)
# То, что касается жителей напрямую, берём всегда, даже если источник официальный.
USEFUL = re.compile(
    r"отключ|подключат|выплат|пособи|пенси|льгот|тариф|перекр|эвакуац|перевозк|маршрут|\bдорог(а|и|у|е|ах|ам)?\b|"
    r"водоснабж|отоплен|погод|штормов|лавин|паводк|пожар|вакцин|приглаша", re.I)
MOSCOW = timezone(timedelta(hours=3))
# В анонсе официоз выдают первые слова: «Глава КЧР … провёл», «Пленарное заседание».
OFFICIAL_LEAD = re.compile(r"\bглав[аыеу] (кчр|карачаев|республик)|темрезов|премьер|министр|депутат|парламент|заседани|совещани", re.I)
OUT = Path(__file__).resolve().parent.parent / "data" / "news.json"
SUMMARY_CHARS, HEADLINE_CHARS = 280, 220
PLACE = re.compile(
    r"\d|(?-i:[А-ЯЁ]{2,})|черкес|карачаев|архыз|домба|теберд|джегут|зеленчук|учкекен|хабез|преграда|урупск|учкулан|хурзук|"
    r"эльбрус|кубан|кавказ|республик", re.I)
SHORT = ("им", "ул", "пр", "гг", "св", "ст", "пос", "тыс", "млн", "руб")
SENTENCE_END = re.compile(
    r"(?<=[.!?…])(?<!\b\w\.)" + "".join(rf"(?<!\b{a}\.)" for a in SHORT) + r" (?=[«\"—–]?\s?[А-ЯЁA-Z\d])"
    # Подзаголовок без точки сливается с текстом: предлог с большой буквы начинает новую фразу.
    r"|(?<=[а-яё]{3}) (?=(?:В|На|С|К|О|По|За|Из|От|У|Это|Он|Она|Они) [а-яё])")
KEEP_ITEMS, KEEP_DAYS, MAX_BYTES = 80, 30, 5_000_000
UA = {"User-Agent": "kchr-portal-news/1.0 (+https://stokhch.github.io/kchr/)"}


def read_rss(raw):
    """Заголовок, ссылка, дата и анонс каждой записи RSS."""
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("в ленте есть DOCTYPE")
    for node in ET.fromstring(raw.strip()).iter("item"):
        try:
            date = parsedate_to_datetime((node.findtext("pubDate") or "").strip())
        except (TypeError, ValueError):
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        yield unescape(node.findtext("title") or ""), (node.findtext("link") or "").strip(), date, node.findtext("description")


def read_rutube(raw):
    """То же для списка видео канала на Rutube: только короткие сюжеты. Время там московское."""
    for v in json.loads(raw)["results"]:
        hidden = v.get("is_hidden") or v.get("is_deleted") or v.get("is_livestream")
        if hidden or not v.get("publication_ts") or not 0 < (v.get("duration") or 0) <= MAX_STORY_SECONDS:
            continue
        date = datetime.fromisoformat(v["publication_ts"])
        yield v["title"], v["video_url"], date if date.tzinfo else date.replace(tzinfo=MOSCOW), v.get("description")


def words(text):
    return {w[:5] for w in re.findall(r"\w{4,}", text.lower())}


def is_vague(title):
    """Короткий заголовок без места, числа и названия организации не говорит, что произошло."""
    return len(title.split()) <= 7 and not PLACE.search(title)


def clean(text):
    """Анонс без разметки, хэштегов, ссылок и призывов подписаться."""
    text = re.sub(r"<[^>]+>", " ", unescape(text or ""))
    text = re.split(r"подписывайтесь|подпишитесь|\[…\]|\[\.\.\.\]|https?://|t\.me/|vk\.com", text, flags=re.I)[0]
    return re.sub(r"\s+", " ", re.sub(r"#\w+", "", text)).strip()


def digest(text, title):
    """Из очищенного анонса: (заголовок на замену или "", краткое содержание или ""). Все слова принадлежат изданию."""
    sentences = [s if s[-1] in ".!?…" else s + "." for s in SENTENCE_END.split(text) if s]
    headline = ""
    if is_vague(title):
        for n, s in enumerate(sentences[:2]):
            # Нужна фраза с именем, местом, названием или числом, иначе она не понятнее заголовка.
            if 30 <= len(s) <= HEADLINE_CHARS and re.search(r"\d|(?<=\s)[«\"]?[А-ЯЁ]", s):
                headline, sentences = s.rstrip("."), sentences[n + 1:]
                break
    out, limit = "", SUMMARY_CHARS - len(headline)
    for s in sentences:
        if not out and re.match(r"мэр\b", s, re.I):  # «Мэр сообщил о заседании…» ничего не добавляет
            break
        if not out and len(words(s) - words(headline or title)) < 3:  # пересказ заголовка тоже
            continue
        if len(out) + 1 + len(s) > limit:
            if not out and not headline:
                out = s[:limit].rsplit(" ", 1)[0].rstrip(" ,;:—–-") + "…"
            break
        out = f"{out} {s}".strip()
    return headline, out


def parse(raw, source, now):
    """Записи ленты, которые относятся к республике."""
    items = []
    for title, link, date, text in (read_rutube if source.get("kind") == "rutube" else read_rss)(raw):
        title = re.sub(r"\s+", " ", title).strip()
        if not title or not re.match(source["only"], link) or date > now + timedelta(hours=1):
            continue
        item = {
            "title": title,
            "url": link,
            "date": date.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": source["name"],
        }
        text = clean(text)
        if is_official(title, text):
            item["official"] = True  # merge уберёт и прежнюю запись с этой ссылкой
        headline, summary = digest(text, title)
        if headline:
            item["headline"] = headline
        if summary:
            item["summary"] = summary
        if source.get("note"):
            item["note"] = source["note"]
        items.append(item)
    return items


def is_official(title, text=""):
    return bool(OFFICIAL.search(title) or OFFICIAL_LEAD.search(text[:60])) and not USEFUL.search(title)


def merge(old, new, now):
    """Свежая запись заменяет старую с той же ссылкой; старше KEEP_DAYS и официоз не хранятся."""
    since = (now - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    by_url = {i["url"]: i for i in old + new if i["date"] >= since}
    fit = [i for i in by_url.values() if not i.get("official") and not is_official(i["title"])]
    return sorted(fit, key=lambda i: (i["date"], i["url"]), reverse=True)[:KEEP_ITEMS]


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
