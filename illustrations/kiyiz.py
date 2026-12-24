"""Рисунки для crafts.html: три вида войлочных ковров и элементы узора.

Это схемы по описаниям К. М. Текеева и А. Я. Кузнецовой, а не копии музейных ковров.
Запуск из корня репозитория: python illustrations/kiyiz.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets" / "images"
CREAM, BLACK, GREY, ASH = "#efe6d6", "#241a17", "#a0968c", "#6f655d"
ORANGE, RED, GREEN = "#d9742b", "#a8261d", "#23633a"

# Лёгкая неровность края, как у свалянной шерсти.
FELT = ('<filter id="f" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".045" '
        'numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="{}"/></filter>')


def save(name, w, h, body, rough=7):
    (OUT / f"r_{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
        f'<defs>{FELT.format(rough)}</defs><g filter="url(#f)">{body}</g></svg>\n', encoding="utf-8")


def rect(x, y, w, h, c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'


def poly(points, c, extra=""):
    return f'<path d="M{"L".join(f"{x:g} {y:g}" for x, y in points)}Z" fill="{c}"{extra}/>'


def rhomb(cx, cy, rx, ry, c, extra=""):
    return poly([(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)], c, extra)


def horns(cx, cy, size, c, turns=(0, 90, 180, 270), width=15):
    """Къочхар мюйюз: пара рогов на общем стебле, повторённая поворотом."""
    k = size / 200
    pair = ("M0 0V-42C0 -76 -28 -90 -50 -80C-75 -69 -75 -36 -53 -31C-36 -27 -26 -46 -40 -55"
            "M0 -42C0 -76 28 -90 50 -80C75 -69 75 -36 53 -31C36 -27 26 -46 40 -55")
    return (f'<g transform="translate({cx:g} {cy:g}) scale({k:g})" fill="none" stroke="{c}" stroke-width="{width}" '
            f'stroke-linecap="round">' + "".join(f'<path d="{pair}" transform="rotate({t})"/>' for t in turns) + "</g>")


def cells(cx, cy, rx, ry, n, colours, line=BLACK, gap=5):
    """Ромб, разбитый решёткой на n × n клеток («глаза», кёз)."""
    out = rhomb(cx, cy, rx + 16, ry + 16 * ry / rx, line)
    for i in range(n):
        for j in range(n):
            x = cx + (i - j) * rx / n
            y = cy + (i + j - n + 1) * ry / n
            out += rhomb(x, y, rx / n - gap, ry / n - gap * ry / rx, colours[(i, j)] if isinstance(colours, dict) else colours)
    return out


NINE = {(i, j): ORANGE if (i, j) == (1, 1) else CREAM if (i + j) % 2 == 0 else ASH for i in range(3) for j in range(3)}


def curtain(w, h, n):
    """Джыйгъыч кийиз: белая аппликация по чёрному, зигзаг перегородок, кайма, бахрома."""
    body, step, field = rect(0, 0, w, h, BLACK), w / n, h * .68
    zig = [(i * step / 2, 26 if i % 2 else field) for i in range(2 * n + 1)]
    body += (f'<path d="M{"L".join(f"{x:g} {y:g}" for x, y in zig)}" fill="none" stroke="{CREAM}" stroke-width="20" '
             f'stroke-dasharray="26 9"/>')
    for i in range(n + 1):
        x = i * step
        body += horns(x, field * .4, step * .5, CREAM) + rhomb(x, field * .4, 26, 26, RED)
        if i < n:
            body += horns(x + step / 2, field * .72, step * .5, CREAM) + rhomb(x + step / 2, field * .72, 26, 26, RED)
    top, bh = field + 22, h * .17
    body += rect(0, top, w, 9, CREAM) + rect(0, top + bh, w, 9, CREAM)
    m = n * 4
    for i in range(m):
        body += horns((i + .5) * w / m, top + bh * .8, w / m * 1.02, CREAM, (0,), 17)
    y = top + bh + 9
    for i in range(int(w / 15)):
        body += f'<path d="M{i * 15 + 7} {y:g}v{h - y - 12:g}" stroke="{CREAM if i % 2 else ASH}" stroke-width="8"/>'
    return body


def ala():
    body = rect(0, 0, 900, 600, BLACK) + rect(22, 22, 856, 556, CREAM)
    for i in range(18):  # зубчатая кайма из треугольников
        x = 22 + i * 856 / 18
        s = 856 / 18
        body += poly([(x, 22), (x + s, 22), (x + s / 2, 66)], BLACK) + poly([(x, 578), (x + s, 578), (x + s / 2, 534)], BLACK)
    for i in range(12):
        y, s = 22 + i * 556 / 12, 556 / 12
        body += poly([(22, y), (22, y + s), (66, y + s / 2)], BLACK) + poly([(878, y), (878, y + s), (834, y + s / 2)], BLACK)
    body += rect(76, 76, 748, 448, BLACK) + rect(88, 88, 724, 424, GREY)
    for i in range(4):  # пирамидки из треугольников между ромбами
        x = 88 + i * 724 / 3
        for d in (1, -1):
            edge = 88 if d == 1 else 512
            for k, c in enumerate((BLACK, CREAM, BLACK, ORANGE)):
                r = 92 - k * 23
                pts = [(max(88, x - r), edge), (min(812, x + r), edge), (x, edge + d * r * 1.6)]
                body += poly(pts, c)
    for i in range(3):
        body += cells(88 + (i + .5) * 724 / 3, 300, 98, 168, 3, NINE)
    return body


def trefoil(x, y, a, c):
    return (f'<g transform="translate({x:g} {y:g}) rotate({a})" fill="{c}"><path d="M0 8C-9 -12 -8 -30 0 -44C8 -30 9 -12 0 8Z"/>'
            '<path d="M0 8C-20 4 -32 -8 -34 -26C-16 -24 -4 -12 0 8Z"/><path d="M0 8C20 4 32 -8 34 -26C16 -24 4 -12 0 8Z"/></g>')


def bichgen():
    """Бичген кийиз: из двух войлоков вырезают один узор и меняют куски местами."""
    def rug(x, a, b):
        g = rect(0, 0, 430, 580, b) + rect(16, 16, 398, 548, CREAM) + rect(21, 21, 388, 538, a)
        g += rect(88, 88, 254, 404, CREAM) + rect(93, 93, 244, 394, b)
        for c, w in ((CREAM, 30), (a, 19)):
            g += horns(215, 290, 236, c, (0, 180), w) + horns(215, 290, 190, c, (90, 270), w)
        g += rhomb(215, 290, 44, 44, CREAM) + rhomb(215, 290, 36, 36, a)
        for y, t in ((150, 0), (430, 180)):
            g += trefoil(215, y, t, a)
        for i in range(5):
            for y, t in ((58, 0), (530, 180)):
                g += trefoil(67 + i * 74, y, t, b)
        for i in range(5):
            for xx, t in ((58, 270), (380, 90)):
                g += trefoil(xx, 142 + i * 74, t, b)
        return f'<g transform="translate({x} 10)">{g}</g>'
    return rect(0, 0, 900, 600, "#d9cbb8") + rug(12, RED, GREEN) + rug(458, GREEN, RED)


def tile(body, ground=CREAM):
    return rect(0, 0, 400, 400, ground) + body


def motifs():
    save("m_horn", 400, 400, tile(horns(200, 200, 350, CREAM) + rhomb(200, 200, 38, 38, RED), BLACK), 5)
    save("m_kez", 400, 400, tile(cells(200, 200, 160, 160, 3, NINE, gap=7), GREY), 5)
    row = ""
    for r in range(4):
        for i in range(5):
            x = i * 100 - (50 if r % 2 else 0)
            row += poly([(x, r * 100 + 96), (x + 100, r * 100 + 96), (x + 50, r * 100 + 8)], (BLACK, ASH, BLACK, ORANGE)[r])
    save("m_dua", 400, 400, tile(row), 5)
    bricks = ""
    for r in range(5):
        for i in range(-1, 4):
            bricks += rect(i * 130 + (r % 2) * 65 + 6, r * 80 + 8, 118, 64, (BLACK, ORANGE, ASH)[(i + r) % 3])
    save("m_lokum", 400, 400, tile(bricks), 5)
    legs = ""
    for r in range(3):
        for i in range(3):
            cx, cy, d = 66.7 + i * 133.3, 66.7 + r * 133.3, 1 if (i + r) % 2 else -1
            legs += rhomb(cx, cy, 64, 64, BLACK) + rhomb(cx, cy, 50, 50, CREAM)
            legs += f'<path d="M{cx - 25 * d:g} {cy - 25}L{cx + 25 * d:g} {cy + 25}" stroke="{BLACK}" stroke-width="24"/>'
    save("m_legs", 400, 400, tile(legs, GREY), 5)
    chain = ""
    for r, c in ((0, BLACK), (1, ORANGE), (2, BLACK)):
        for i in range(5):
            cx, cy = i * 100, 70 + r * 130
            chain += rhomb(cx, cy, 58, 52, c) + rhomb(cx, cy, 34, 29, CREAM) + rhomb(cx, cy, 14, 12, c)
    save("m_chain", 400, 400, tile(chain), 5)


save("cover", 1200, 1000, curtain(1200, 1000, 2), 9)
save("jyigych", 900, 600, curtain(900, 600, 2))
save("ala", 900, 600, ala())
save("bichgen", 900, 600, bichgen())
motifs()
