"""Рисунки для masters.html: кованый светец с головками козлов и нож бычакъ с ножнами и шилом.

Это условные схемы по описаниям А. Я. Кузнецовой и рассказам мастеров, а не копии музейных вещей.
Запуск из корня репозитория: python illustrations/masters.py
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "images"


def save(name, w, h, body, defs=""):
    (OUT / f"r_{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
        f"<defs>{defs}</defs>{body}</svg>\n", encoding="utf-8")


def twisted(x, y1, y2, r=9, step=15):
    """Витой железный стержень."""
    out = f'<rect x="{x - r}" y="{y1}" width="{2 * r}" height="{y2 - y1}" fill="#3b3532"/>'
    y = y1
    while y < y2 - step:
        out += f'<path d="M{x - r} {y + step}L{x + r} {y}" stroke="#8b7c70" stroke-width="3.5"/>'
        y += step
    return out


def goat(x, y, k, flip=1):
    """Головка козла на изогнутой шее, рога закручены назад."""
    return (f'<g transform="translate({x} {y}) scale({k * flip} {k})" fill="none" stroke="#4a423d" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M0 120C6 70 40 78 62 40" stroke-width="17"/>'
            '<path d="M52 22L112 44L104 60L60 58Z" fill="#4a423d" stroke-width="7"/>'
            '<path d="M66 22C58 -30 12 -46 -14 -18C-30 2 -12 24 4 12" stroke-width="10"/>'
            '<path d="M104 60L98 82" stroke-width="7"/>'
            '<path d="M54 30L34 34" stroke-width="7"/>'
            '<path d="M58 -14L50 -4M36 -31L32 -19M10 -34L12 -22" stroke="#a08f80" stroke-width="4"/>'
            '<circle cx="76" cy="39" r="4.5" fill="#f0b25a" stroke="none"/></g>')


def light():
    w, h = 1200, 1000
    defs = ('<radialGradient id="g" cx=".56" cy=".27" r=".75"><stop offset="0" stop-color="#e58a35"/><stop offset=".22" stop-color="#9b4a24"/>'
            '<stop offset=".55" stop-color="#4a231b"/><stop offset="1" stop-color="#1d1213"/></radialGradient>'
            '<radialGradient id="c" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffd98a" stop-opacity=".85"/><stop offset="1" stop-color="#ffb14a" stop-opacity="0"/></radialGradient>')
    b = f'<rect width="{w}" height="{h}" fill="url(#g)"/>'
    for i, y in enumerate(range(0, 860, 107)):   # бревенчатая стена
        b += f'<path d="M0 {y}H{w}" stroke="#120b0b" stroke-opacity=".5" stroke-width="9"/><path d="M0 {y + 12}H{w}" stroke="#ffbe78" stroke-opacity=".07" stroke-width="5"/>'
    b += f'<rect y="860" width="{w}" height="140" fill="#170f0f"/><path d="M0 860H{w}" stroke="#8a4a2a" stroke-opacity=".6" stroke-width="5"/>'
    b += '<circle cx="690" cy="245" r="260" fill="url(#c)"/>'
    b += '<path d="M600 860C560 905 505 925 462 940M600 860C640 905 695 925 738 940M600 850V948" stroke="#3b3532" stroke-width="19" fill="none" stroke-linecap="round"/>'
    b += twisted(600, 420, 868, 11, 17)
    b += goat(612, 486, 1.55) + goat(588, 486, 1.55, -1)
    b += '<path d="M600 690C540 690 520 640 556 622C584 612 592 648 570 652M600 690C660 690 680 640 644 622C616 612 608 648 630 652" stroke="#4a423d" stroke-width="12" fill="none" stroke-linecap="round"/>'
    b += '<path d="M600 430C600 380 578 372 578 334M600 430C600 380 622 372 622 334" stroke="#3b3532" stroke-width="15" fill="none" stroke-linecap="round"/>'
    b += '<path d="M480 402L694 268L700 279L487 414Z" fill="#c98c4c"/><path d="M660 289L694 268L700 279L668 300Z" fill="#2a1712"/>'
    b += '<path d="M690 280C650 240 676 205 696 150C708 196 748 214 726 262C718 280 702 286 690 280Z" fill="#f7962f"/><path d="M695 276C676 252 692 232 702 200C710 226 728 240 716 264C710 276 702 279 695 276Z" fill="#ffe9a8"/>'
    for x, y in ((742, 190), (668, 128), (726, 104), (640, 176)):
        b += f'<circle cx="{x}" cy="{y}" r="4" fill="#ffc46b"/>'
    save("light", w, h, b, defs)


def knife():
    w, h = 1200, 560
    defs = ('<linearGradient id="s" x2="0" y2="1"><stop offset="0" stop-color="#8d969b"/><stop offset=".45" stop-color="#e6eaec"/><stop offset="1" stop-color="#b3bcc1"/></linearGradient>'
            '<linearGradient id="h" x2="0" y2="1"><stop offset="0" stop-color="#8a5f3a"/><stop offset=".5" stop-color="#5a3a22"/><stop offset="1" stop-color="#2f1d12"/></linearGradient>')
    b = f'<rect width="{w}" height="{h}" fill="#e9dcc6"/>'
    # нож
    b += '<path d="M455 96H880C940 98 1000 118 1062 160C985 172 930 174 880 174H455Z" fill="url(#s)" stroke="#5c666b" stroke-width="3"/><path d="M470 158H885C935 158 985 156 1030 155" stroke="#fff" stroke-width="3" fill="none" opacity=".8"/>'
    b += '<path d="M455 90C400 84 340 92 280 88C220 84 170 78 140 92C118 108 118 160 138 180C168 196 220 184 280 184C340 184 400 186 455 180Z" fill="url(#h)"/>'
    b += '<rect x="430" y="87" width="28" height="97" rx="5" fill="#b98a3e"/><circle cx="215" cy="136" r="9" fill="#c99b4b"/><circle cx="365" cy="136" r="9" fill="#c99b4b"/>'
    for x in range(160, 420, 26):
        b += f'<path d="M{x} 104C{x + 10} 120 {x - 6} 148 {x + 6} 168" stroke="#c39a6c" stroke-opacity=".28" stroke-width="4" fill="none"/>'
    # ножны
    b += '<path d="M250 300H880C950 304 1010 330 1050 366C1010 398 950 420 880 424H250C236 400 236 324 250 300Z" fill="#3a2019"/>'
    b += '<path d="M268 316H876C936 320 988 342 1018 366C988 388 936 406 876 408H268" fill="none" stroke="#c9a06b" stroke-width="3" stroke-dasharray="11 8"/>'
    b += '<rect x="244" y="294" width="46" height="136" rx="7" fill="#b98a3e"/><circle cx="1050" cy="366" r="13" fill="#b98a3e"/>'
    b += '<g transform="translate(560 362)" fill="none" stroke="#c9a06b" stroke-width="7" stroke-linecap="round">' + "".join(
        f'<path d="M0 0V-14C0 -36 -26 -40 -34 -26C-38 -14 -24 -8 -18 -18M0 -14C0 -36 26 -40 34 -26C38 -14 24 -8 18 -18" transform="translate({x} 0) rotate({r})"/>'
        for x in (0, 130) for r in (0, 180)) + "</g>"
    b += '<path d="M330 300C330 250 392 250 392 300" stroke="#3a2019" stroke-width="15" fill="none"/>'
    # шило
    b += '<path d="M430 494H800L812 499L800 504H430Z" fill="#7b858a"/><path d="M250 484H420C436 488 436 510 420 514H250C232 508 232 490 250 484Z" fill="url(#h)"/><rect x="414" y="482" width="18" height="34" rx="4" fill="#b98a3e"/>'
    save("bychak", w, h, b, defs)


light()
knife()
