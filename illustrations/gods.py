"""Рисунки богов для spirits.html: девять образов по описаниям мифологических текстов.

Это современные рисунки портала, а не копии древних изображений и не копии рисунков из книг.
Откуда взята каждая черта, сказано в подписях на странице.
Запуск из корня репозитория: python illustrations/gods.py (нужны Chromium и Pillow).
"""
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

W, H = 1000, 1400
OUT = Path(__file__).resolve().parent.parent / "assets" / "images"
CREAM, INK, GOLD, RED = "#f3e8d2", "#1d1620", "#e3a83a", "#a8301f"

DEFS = """
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="3"/>
<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  .9 0 0 0 -.36"/></filter>
<filter id="wool" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".012 .05" numOctaves="3" seed="8"/>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 .95  0 0 0 0 .85  .9 0 0 0 -.4"/></filter>
<filter id="edge" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="6"/></filter>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="26"/></filter>
<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>
<radialGradient id="halo"><stop offset="0" stop-color="#fff3cf" stop-opacity=".95"/><stop offset=".45" stop-color="#ffd77a" stop-opacity=".45"/><stop offset="1" stop-color="#ffd77a" stop-opacity="0"/></radialGradient>
"""


def p(d, fill="none", extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def line(d, color, width, extra=""):
    return p(d, "none", f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}')


def c(x, y, r, fill, extra=""):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" {extra}/>'


def g(body, extra=""):
    return f"<g {extra}>{body}</g>"


def at(body, x, y, k=1, flip=False, turn=0):
    return g(body, f'transform="translate({x:g} {y:g}) rotate({turn:g}) scale({-k if flip else k:g} {k:g})"')


def sym(body):
    """Рисунок и его зеркало относительно оси x = 0."""
    return body + g(body, 'transform="scale(-1 1)"')


def sky(*stops):
    s = "".join(f'<stop offset="{o}" stop-color="{col}"/>' for o, col in stops)
    return f'<defs><linearGradient id="sky" x2="0" y2="1">{s}</linearGradient></defs><rect width="{W}" height="{H}" fill="url(#sky)"/>'


def halo(x, y, r, opacity=1):
    return c(x, y, r, "url(#halo)", f'opacity="{opacity}"')


def stars(n, seed, y1=1000, color="#fff4d6"):
    r = random.Random(seed)
    return "".join(c(r.uniform(60, 940), r.uniform(60, y1), r.choice((1.6, 2.2, 3, 4.4)), color, f'opacity="{r.uniform(.45, 1):.2f}"')
                   for _ in range(n))


def spark(x, y, r, color="#fff4d6"):
    q = r * .13
    return p(f"M{x} {y-r}L{x+q} {y-q}L{x+r} {y}L{x+q} {y+q}L{x} {y+r}L{x-q} {y+q}L{x-r} {y}L{x-q} {y-q}Z", color)


def ridge(y, amp, step, color, seed, snow=None):
    """Гряда гор; со snow у вершин белые шапки."""
    r = random.Random(seed)
    top, x = [(-60, y)], -60
    up = True
    while x < W + 60:
        x += step * r.uniform(.6, 1.3)
        top.append((x, y - amp * r.uniform(.55, 1) if up else y - amp * r.uniform(0, .3)))
        up = not up
    out = p("M" + "L".join(f"{a:.0f} {b:.0f}" for a, b in top) + f"L{W+90} {H}L-60 {H}Z", color)
    if snow:
        for i in range(1, len(top) - 1):
            (x0, y0), (x1, y1), (x2, y2) = top[i - 1:i + 2]
            if y1 < y0 and y1 < y2:
                a, b = .36, .42
                lx, ly, rx, ry = x1 + (x0 - x1) * a, y1 + (y0 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b
                w = rx - lx
                out += p(f"M{x1:.0f} {y1:.0f}L{rx:.0f} {ry:.0f}L{lx+w*.72:.0f} {ry-14:.0f}L{lx+w*.55:.0f} {ry+16:.0f}"
                         f"L{lx+w*.36:.0f} {ly-12:.0f}L{lx+w*.2:.0f} {ly+10:.0f}L{lx:.0f} {ly:.0f}Z", snow)
    return out


def elbrus(x, y, k, body="#5d7391", snow="#f4f1ea", shade="#b9c6d6"):
    """Двуглавый Эльбрус, основание в точке y."""
    return at(p("M-520 0C-400 -70 -330 -150 -250 -235C-215 -272 -180 -290 -150 -286C-110 -280 -80 -232 -30 -222C10 -214 50 -262 95 -268"
                "C140 -274 175 -240 215 -196C300 -105 400 -50 520 0Z", body)
              + p("M-345 -140C-300 -185 -270 -215 -250 -235C-215 -272 -180 -290 -150 -286C-110 -280 -80 -232 -30 -222C10 -214 50 -262 95 -268"
                  "C140 -274 175 -240 215 -196C245 -163 275 -135 305 -110L250 -122L222 -84L170 -138L130 -78L84 -140L30 -92L-20 -150L-62 -88L-120 -150L-170 -84L-222 -150L-270 -104L-300 -142Z", snow)
              + p("M-150 -286C-110 -280 -80 -232 -30 -222L-62 -88L-120 -150L-138 -118C-120 -180 -128 -240 -150 -286Z"
                  "M95 -268C140 -274 175 -240 215 -196C245 -163 275 -135 305 -110L250 -122L222 -84L170 -138C150 -190 125 -236 95 -268Z", shade), x, y, k)


def hornpair(size, color, width=15):
    """Къочхар мюйюз, бараний рог войлочных ковров."""
    d = "M0 0V-42C0 -76 28 -90 50 -80C75 -69 75 -36 53 -31C36 -27 26 -46 40 -55"
    return g(sym(line(d, color, width)), f'transform="scale({size/100})"')


def frame(main, light):
    """Рама, как край войлочного ковра: два канта и бараньи рога по углам."""
    out = p(f"M0 0H{W}V{H}H0ZM46 46V{H-46}H{W-46}V46Z", main, 'fill-rule="evenodd"')
    out += f'<rect x="46" y="46" width="{W-92}" height="{H-92}" fill="none" stroke="{light}" stroke-width="7"/>'
    for i in range(1, 20):
        out += at(p("M0 -11L14 0L0 11L-14 0Z", light), i * 50, 22) + at(p("M0 -11L14 0L0 11L-14 0Z", light), i * 50, H - 22)
    for i in range(1, 28):
        out += at(p("M0 -14L11 0L0 14L-11 0Z", light), 22, i * 50) + at(p("M0 -14L11 0L0 14L-11 0Z", light), W - 22, i * 50)
    for x, y, t in ((52, 52, 135), (W - 52, 52, 225), (52, H - 52, 45), (W - 52, H - 52, 315)):
        out += at(hornpair(74, light), x, y, 1, turn=t)
    return out


# ---- лица и фигуры: ось x = 0, подбородок около y = 105, макушка около y = -120 ----

def face(skin, shade, brow, eye="#2a1c18", lip="#9c4a38", stern=False, lids=None):
    out = p("M-40 70V170H40V70Z", shade)
    out += p("M0 -122C62 -122 88 -74 86 -14C84 50 46 112 0 114C-46 112 -84 50 -86 -14C-88 -74 -62 -122 0 -122Z", skin)
    out += p("M0 -122C62 -122 88 -74 86 -14C84 50 46 112 0 114C26 84 30 60 8 46L16 40L4 -20C6 -60 22 -100 0 -122Z", shade, 'opacity=".55"')
    drop = 9 if stern else -8
    out += sym(p(f"M14 {-26+drop}C30 {-46} 58 {-48} 76 -28C58 -38 34 -36 15 {-16+drop}Z", brow))
    out += sym(p("M18 -4C28 -20 54 -22 68 -6C54 6 32 8 18 -4Z", "#fbf6ea") + c(43, -7, 9.5, eye) + c(46, -10, 2.6, "#fff")
               + line("M16 -3C28 -21 54 -23 70 -6", lids or brow, 5))
    out += line("M5 -20L15 38C10 46 0 47 -8 43" if stern else "M9 8L14 36C10 44 2 45 -6 42", brow, 4.5, 'opacity=".75"')
    out += p("M-26 66C-14 66 -6 63 0 67C6 63 14 66 26 66C14 84 -14 84 -26 66Z", lip)
    return out


def beard(color, shade, length=300, width=112):
    n, m = length, width
    out = p(f"M-87 -8C-104 60 -{m} 120 -{m*.92:g} {n*.55:g}C-{m*.75:g} {n*.8:g} -30 {n*.92:g} 0 {n}C30 {n*.92:g} {m*.75:g} {n*.8:g} {m*.92:g} {n*.55:g}"
            f"C{m} 120 104 60 87 -8C78 34 52 52 26 54C12 48 -12 48 -26 54C-52 52 -78 34 -87 -8Z", color)
    out += sym(line(f"M62 62C78 120 70 {n*.5:g} 44 {n*.72:g}", shade, 5) + line(f"M36 84C46 140 40 {n*.55:g} 18 {n*.84:g}", shade, 5)
               + line(f"M84 46C98 110 92 {n*.42:g} 76 {n*.58:g}", shade, 4))
    out += line(f"M0 96C8 150 -6 {n*.6:g} 0 {n*.88:g}", shade, 5)
    out += p("M-26 72C-12 64 12 64 26 72C12 82 -12 82 -26 72Z", "#8d4334")
    out += sym(p("M0 56C24 48 52 58 66 88C44 78 22 76 0 66Z", color) + line("M8 61C28 58 44 66 56 78", shade, 3.5))
    return out


def almonds(n, r0, r1, color, start=0, wide=.2):
    out = ""
    for i in range(n):
        a = start + i * 360 / n
        out += g(p(f"M0 {-r0}C{(r1-r0)*wide:g} {-(r0+(r1-r0)*.4):g} 0 {-r1} 0 {-r1}C0 {-r1} {-(r1-r0)*wide:g} {-(r0+(r1-r0)*.4):g} 0 {-r0}Z", color), f'transform="rotate({a:g})"')
    return out


def wing(color, tip, line_color, rows=3):
    """Правое крыло: корень в (0, 0), размах вправо и вверх."""
    out = ""
    for row in range(rows):
        n, ln = 9 - row, 330 - row * 88
        for i in range(n):
            a = 12 + i * (100 / n)
            x, y = 26 + i * (15 - row), -20 - i * (22 - row * 2)
            shape = p(f"M0 0C{ln*.3:g} -34 {ln*.8:g} -30 {ln} 0C{ln*.8:g} 24 {ln*.3:g} 24 0 0Z", tip if row == 0 else color,
                      f'stroke="{line_color}" stroke-width="3"')
            out += at(shape, x, y, 1, turn=58 - a)
    return out + p("M-14 24C0 -60 60 -160 150 -236C166 -210 150 -170 120 -130C80 -76 50 -10 40 40Z", color, f'stroke="{line_color}" stroke-width="3"')


def beast(coat, shade, hoof="#3b2c2a", legs=(0, 1, 2, 3), eye="#241a17"):
    """Олень или тур в профиль, смотрит вправо. Копыта на y = 0, холка около y = -300."""
    leg = {0: "M-150 -190C-172 -130 -160 -96 -176 -56L-182 0H-154L-142 -58C-130 -100 -108 -130 -96 -178Z",
           1: "M-104 -190C-112 -130 -92 -100 -104 -56L-108 0H-80L-72 -60C-62 -100 -64 -140 -56 -186Z",
           2: "M70 -190C66 -130 74 -96 64 -56L58 0H86L96 -58C106 -100 116 -140 120 -196Z",
           3: "M112 -200C122 -140 134 -100 128 -56L124 0H152L162 -60C166 -110 160 -150 156 -214Z"}
    out = "".join(p(leg[i], shade if i in (1, 2) else coat) + p({0: "M-181 -14L-182 0H-154L-151 -14Z", 1: "M-107 -14L-108 0H-80L-78 -14Z",
                  2: "M59 -14L58 0H86L88 -14Z", 3: "M125 -14L124 0H152L154 -14Z"}[i], hoof) for i in sorted(legs, key=lambda i: i in (0, 3)))
    out += p("M-196 -232C-214 -238 -222 -262 -206 -276C-198 -262 -186 -262 -176 -268Z", coat)
    out += p("M-190 -236C-196 -290 -140 -308 -80 -300C-20 -292 40 -300 84 -318C116 -340 134 -384 146 -430L206 -410"
             "C204 -350 196 -290 172 -232C156 -190 110 -170 60 -172C0 -174 -50 -160 -100 -168C-160 -176 -186 -196 -190 -236Z", coat)
    out += p("M-186 -216C-170 -190 -130 -200 -80 -196C0 -190 60 -206 110 -210C140 -214 160 -230 178 -250C166 -196 124 -170 60 -172"
             "C0 -174 -50 -160 -100 -168C-150 -174 -178 -188 -186 -216Z", shade)
    out += p("M146 -420C138 -456 158 -488 192 -490C222 -490 238 -470 262 -448C282 -432 296 -424 292 -408C286 -392 262 -394 236 -396C222 -384 210 -378 196 -372Z", coat)
    out += p("M292 -408C286 -392 262 -394 236 -396C250 -404 276 -404 292 -408Z", shade) + c(284, -421, 6, hoof)
    out += p("M212 -458C220 -468 234 -464 236 -452C228 -448 218 -450 212 -458Z", eye)
    out += p("M166 -478C140 -496 118 -494 104 -480C120 -466 142 -462 162 -464Z", coat, f'stroke="{shade}" stroke-width="5"')
    return out


def robe(color, dark, shoulder=170, hem=330, length=760, waist=None):
    """Одеяние от плеч (y = 140) до подола."""
    w = waist or shoulder * .92
    mid = 140 + length * .42
    side = f"C{shoulder*.8:g} 150 {shoulder} 176 {shoulder} 230C{shoulder} 300 {w} {mid-70:g} {w} {mid:g}C{w+24:g} {mid+140:g} {hem*.94:g} {length} {hem} {140+length}"
    neg = f"C-{hem*.94:g} {length} -{w+24:g} {mid+140:g} -{w} {mid:g}C-{w} {mid-70:g} -{shoulder} 300 -{shoulder} 230C-{shoulder} 176 -{shoulder*.8:g} 150 -52 134Z"
    out = p(f"M-52 134L52 134{side}L-{hem} {140+length}{neg}", color)
    out += p(f"M12 134L52 134{side}L{hem*.24:g} {140+length}C{hem*.16:g} {length*.7:g} 30 {mid:g} 12 134Z", dark, 'opacity=".5"')
    return out


def hand(x, y, skin, turn=0, k=1):
    return at(p("M-20 26C-30 -4 -26 -34 -14 -52C-6 -62 8 -62 16 -52C28 -34 30 -4 20 26Z", skin)
              + line("M-5 -52V-22M8 -52V-22", "#00000055", 3.5) + p("M-22 6C-38 -6 -38 -26 -30 -30C-22 -24 -20 -12 -12 -6Z", skin), x, y, k, turn=turn)


def clasps(y0, n, step, color, w=54):
    """Серебряные застёжки на груди."""
    return "".join(sym(p(f"M4 {y0+i*step}L{w} {y0+i*step-9}L{w+12} {y0+i*step}L{w} {y0+i*step+9}Z", color)) + c(0, y0 + i * step, 8, color) for i in range(n))


def cloud(x, y, k, color):
    return at(p("M-190 30C-230 30 -236 -24 -190 -34C-184 -84 -116 -98 -86 -62C-60 -116 26 -116 48 -62C84 -88 140 -66 138 -24C190 -30 206 30 160 32Z", color), x, y, k)


def bolt(x, y, k, color="#ffe9a0", turn=0):
    return at(p("M0 0L-46 130L-8 122L-62 270L50 96L10 104L52 0Z", color), x, y, k, turn=turn)


def crow(x, y, k, flip=False):
    return at(p("M-150 20C-90 10 -70 -30 -30 -58C0 -80 40 -88 62 -78L104 -66L64 -56C70 -10 40 44 -14 48C-50 50 -90 36 -150 20Z", "#17131c")
              + p("M-120 14C-70 0 -40 -34 0 -40C10 0 -20 30 -50 34Z", "#352d44") + c(52, -68, 5, GOLD)
              + line("M-14 46V74M10 42V74", "#17131c", 7), x, y, k, flip)


# ---- девять рисунков ----

def teyri():
    """Облик Тейри в текстах не описан, поэтому лица нет: плащ из ночного неба, солнце и луна в руках."""
    bow = "".join(line(f"M{-600+i*24} 1700V640A{600-i*24} {600-i*24} 0 0 1 {600-i*24} 640V1700", col, 25) for i, col in
                  enumerate(("#a8301f", "#d9702b", "#e8b33c", "#5f9a55", "#3f7fa6", "#4a4b8c")))
    body = robe("#1a2350", "#0c1130", 235, 470, 800, 250)
    r = random.Random(12)
    dots = "".join(c(r.gauss(0, 120), r.uniform(200, 900), r.choice((2, 3, 4.5)), "#fff2cd", f'opacity="{r.uniform(.5, 1):.2f}"') for _ in range(110))
    way = p("M-40 200C60 330 -110 460 10 600C110 720 -60 820 -30 930H90C110 800 170 720 90 590C10 470 130 330 40 200Z", "#cdd6ff", 'opacity=".16" filter="url(#soft)"')
    sleeves = sym(p("M150 160C250 190 330 250 372 330L300 420C250 380 210 360 170 350Z", "#1a2350") + p("M372 330L300 420L284 402L354 312Z", GOLD))
    crown = p("M-92 -86C-98 -150 -120 -196 -146 -236C-96 -226 -58 -196 -42 -160C-34 -210 -18 -254 0 -292C18 -254 34 -210 42 -160C58 -196 96 -226 146 -236C120 -196 98 -150 92 -86C40 -112 -40 -112 -92 -86Z", GOLD)
    crown += p("M0 -292C18 -254 34 -210 42 -160C58 -196 96 -226 146 -236C120 -196 98 -150 92 -86C64 -100 32 -106 0 -106Z", "#b97a1e", 'opacity=".5"')
    crown += c(0, -170, 15, RED) + sym(c(84, -166, 11, RED)) + line("M-88 -92C-40 -116 40 -116 88 -92", "#fff0c0", 6)
    head = halo(0, -10, 330) + p("M-128 150C-150 40 -120 -80 -88 -100H88C120 -80 150 40 128 150Z", "#0c1130")
    oval = "M0 -122C62 -122 88 -74 86 -14C84 50 46 112 0 114C-46 112 -84 50 -86 -14C-88 -74 -62 -122 0 -122Z"
    head += line(oval, "#ffd97c", 26, 'filter="url(#soft)"') + p(oval, "#1c2658", 'stroke="#ffe9ae" stroke-width="7"')
    head += "".join(c(r.uniform(-58, 58), r.uniform(-60, 80), r.choice((1.8, 2.6, 3.6)), "#fff2cd") for _ in range(26)) + spark(0, 0, 40)
    sun = halo(0, 0, 170) + almonds(16, 62, 104, GOLD) + c(0, 0, 58, "#f3b63e") + c(0, 0, 40, "#ffd873")
    moon = halo(0, 0, 150, .6) + p("M20 -66A68 68 0 1 0 20 66A54 54 0 1 1 20 -66Z", "#f1efe4")
    fig = body + g(way + dots) + sleeves + clasps(240, 0, 60, GOLD) + hand(345, 352, "#fff6dc", 40) + hand(-345, 352, "#fff6dc", -40) + head + crown
    return (sky((0, "#0a0e2b"), (.5, "#27336f"), (.78, "#a4577a"), (1, "#f0b36a")) + stars(150, 5, 900)
            + at(bow, 500, 0, .8) + at(fig, 500, 420) + at(sun, 862, 672, 1) + at(moon, 138, 672)
            + elbrus(500, 1345, .98, "#4c5f86") + cloud(130, 1235, .95, "#f6e4d6") + cloud(880, 1225, 1, "#f6e4d6")
            + ridge(1400, 80, 90, "#2c2b4c", 4), "#141a3f", GOLD)


def umay():
    dress = robe("#b8322a", "#6f1620", 160, 330, 850, 128)
    dress += p("M-52 134L0 330L52 134L30 126H-30Z", CREAM) + line("M-54 134L0 334L54 134", GOLD, 10)
    dress += "".join(at(hornpair(70, GOLD, 13), x, 900) for x in (-190, -64, 64, 190)) + line("M-318 935H318", GOLD, 9)
    dress += p("M-130 440C-60 462 60 462 130 440V486C60 508 -60 508 -130 486Z", GOLD) + c(0, 476, 24, RED) + sym(c(70, 470, 10, RED))
    tiara = p("M-90 -70C-92 -130 -104 -176 -128 -214C-86 -204 -56 -178 -42 -148C-34 -190 -18 -226 0 -258C18 -226 34 -190 42 -148C56 -178 86 -204 128 -214C104 -176 92 -130 90 -70C40 -96 -40 -96 -90 -70Z", CREAM)
    tiara += line("M-88 -78C-40 -102 40 -102 88 -78", GOLD, 12) + c(0, -160, 13, RED) + sym(c(78, -146, 9, RED))
    veil = p("M-92 -80C-150 40 -190 260 -210 520C-150 500 -120 420 -104 300L-86 20ZM92 -80C150 40 190 260 210 520C150 500 120 420 104 300L86 20Z", "#fbf3e2")
    hair = sym(p("M0 -112C40 -112 80 -80 88 -20C96 60 104 190 86 300C70 300 62 250 66 180C70 90 70 20 52 -40C34 -66 14 -76 0 -80Z", "#2b1a1c"))
    arms = sym(p("M120 172C180 220 236 300 262 372L196 414C166 360 136 330 110 316Z", "#b8322a") + p("M262 372L196 414L186 396L252 354Z", GOLD))
    lady = at(sym(at(wing("#fff8ea", "#f0cf9a", "#cf9a5c"), 110, 230, 1.12)), 0, 0) + dress + arms + veil + face("#f6d9bd", "#dca987", "#2b1a1c") + hair + tiara
    lady += hand(236, 402, "#f6d9bd", 150) + hand(-236, 402, "#f6d9bd", -150)
    doe = at(wing("#fffdf6", "#ffe2a6", "#d3a45f", 2), 20, -272, .74, True, 34)
    doe += beast("#fffaf0", "#ead6b4", "#8a6440", (0, 2, 3))
    doe += p("M178 -484C140 -520 138 -580 186 -616C168 -570 180 -532 208 -520C240 -530 262 -560 256 -608C294 -562 276 -508 214 -482Z", GOLD)
    doe = halo(20, -260, 400, .7) + doe
    return (sky((0, "#f7c98b"), (.45, "#f6a57d"), (1, "#8a4a78")) + halo(500, 430, 520) + spark(150, 190, 34) + spark(850, 200, 44) + spark(230, 330, 18)
            + ridge(1040, 200, 120, "#a8607f", 7, "#fbe6d3") + at(lady, 500, 400, .96)
            + p("M0 1240C240 1190 420 1230 560 1220C760 1200 880 1230 1000 1210V1400H0Z", "#4d5a3c") + at(doe, 520, 1320, .8)
            + "".join(at(almonds(6, 4, 17, col, i * 20, .5) + c(0, 0, 5, GOLD), x, y) for i, (x, y, col) in enumerate(
                ((130, 1290, CREAM), (215, 1330, "#e58ab0"), (820, 1290, CREAM), (890, 1330, "#e58ab0"), (770, 1335, CREAM), (300, 1290, CREAM)))), "#7c1f28", "#f1c778")


def apsaty():
    fur = robe("#6a4a36", "#35231c", 245, 370, 850, 262)
    r = random.Random(3)
    tufts = "".join(line(f"M{x:.0f} {y:.0f}q{r.uniform(-8,8):.0f} 18 {r.uniform(-6,6):.0f} 34", r.choice(("#8a6448", "#4b3226", "#a07a59")), 6)
                    for x, y in ((r.uniform(-1, 1) * (190 + (yy - 200) * .15), yy) for yy in (r.uniform(200, 940) for _ in range(330))))
    coat = p("M-66 140C-80 420 -110 700 -130 990H130C110 700 80 420 66 140Z", "#d9c7a4") + p("M20 140C40 420 60 700 70 990H130C110 700 80 420 66 140Z", "#a98f68", 'opacity=".6"')
    coat += p("M-92 560C-40 574 40 574 92 560V600C40 614 -40 614 -92 600Z", "#4b2c1f") + c(0, 588, 20, GOLD)
    horn = p("M34 -104C60 -190 150 -260 236 -232C312 -206 326 -110 268 -66C286 -122 262 -176 212 -182C152 -188 104 -140 84 -84Z", "#ffe7a3")
    horn += "".join(line(d, "#c98d2d", 6) for d in ("M86 -190L112 -138", "M134 -230L150 -172", "M194 -238L194 -182", "M250 -224L232 -174", "M292 -178L258 -152", "M302 -120L268 -116"))
    glow = g(sym(p("M34 -104C60 -190 150 -260 236 -232C312 -206 326 -110 268 -66C286 -122 262 -176 212 -182C152 -188 104 -140 84 -84Z", "#ffd97c")), 'filter="url(#glow)"')
    cap = p("M-96 -60C-100 -124 -60 -152 0 -152C60 -152 100 -124 96 -60C50 -84 -50 -84 -96 -60Z", "#efe9dc") + "".join(
        line(f"M{x} -{100-abs(x)*.18:.0f}q6 14 -2 26", "#c9bfa9", 5) for x in range(-78, 84, 17))
    hair = sym(p("M70 -80C104 -40 120 60 132 170C110 176 92 140 84 90Z", "#f4efe4"))
    old = glow + fur + tufts + coat + hair + face("#d9a27c", "#a96f50", "#efe9dc", stern=True, lids="#5d3a2b") + beard("#fbf7ee", "#cfc6b4", 430, 122) + sym(horn) + cap
    staff = line("M262 60C250 300 272 620 256 1000", "#5a3a22", 24) + line("M262 60C258 0 300 -44 344 -20C376 0 360 48 328 44", "#5a3a22", 22)
    arm = p("M176 180C250 230 300 330 300 430L222 448C214 400 190 360 160 340Z", "#6a4a36") + p("M300 430L222 448L220 420L296 402Z", "#efe9dc")
    tur = beast("#f6f1e6", "#cfc4ae", "#4a3a30")
    tur += p("M176 -484C120 -560 30 -590 -26 -540C-66 -500 -54 -434 -8 -420C-28 -462 -14 -504 26 -512C80 -520 130 -486 158 -462Z", "#c79a55")
    tur += "".join(line(d, "#8a6027", 6) for d in ("M128 -526L112 -494", "M84 -556L74 -516", "M34 -564L34 -514", "M-14 -546L6 -504", "M-44 -500L-14 -482", "M-44 -452L-18 -458"))
    tur += p("M262 -396C262 -370 254 -346 240 -330C236 -356 232 -376 236 -396Z", "#e6dcc8")
    return (sky((0, "#152a3f"), (.5, "#3f6a7a"), (1, "#c9b98d")) + stars(60, 9, 420) + spark(500, 120, 40)
            + ridge(760, 330, 150, "#6d8c98", 11, "#f2f0e8") + ridge(960, 200, 110, "#3a5a5c", 5)
            + at(old, 560, 440, .92) + at(staff + arm + hand(262, 420, "#d9a27c", 8), 560, 440, .92)
            + p("M0 1210C200 1150 380 1210 520 1240C720 1280 880 1230 1000 1250V1400H0Z", "#2c3b30") + at(tur, 300, 1300, .8, True)
            + "".join(p(f"M{x} 1400L{x+38} {1400-h}L{x+76} 1400Z", "#1b2a24") for x, h in ((30, 90), (560, 120), (640, 90), (780, 150), (860, 110))), "#1c3336", "#e8cf95")


def baydymat():
    antler = line("M30 -104C44 -170 90 -200 104 -262C112 -300 104 -336 92 -366M62 -172C92 -180 130 -190 146 -232M100 -248C136 -262 168 -276 176 -324M104 -300C80 -318 66 -340 64 -370", "#e9cf9c", 17)
    antler += line("M34 -110C48 -172 92 -204 106 -262", "#b98f52", 5)
    band = p("M-90 -70C-50 -104 50 -104 90 -70V-98C50 -130 -50 -130 -90 -98Z", "#d8dde0") + c(0, -106, 13, "#2f8f86") + sym(c(48, -99, 8, "#2f8f86"))
    hair = sym(p("M0 -114C46 -114 86 -80 92 -10C104 120 150 260 138 470C120 520 92 520 84 470C96 330 64 160 70 40C62 -30 30 -70 0 -80Z", "#a4562a")
               + line("M84 40C92 180 122 300 112 470", "#6f3417", 5))
    dress = robe("#e9eee4", "#8fae9e", 150, 340, 850, 112)
    dress += "".join(at(hornpair(56, "#2f7f74", 14), x, 920) for x in (-225, -112, 0, 112, 225)) + line("M-326 945H326", "#2f7f74", 9)
    dress += p("M-114 452C-50 472 50 472 114 452V488C50 508 -50 508 -114 488Z", "#d8dde0") + c(0, 480, 20, "#2f8f86")
    moon = p("M18 -40A44 44 0 1 0 18 40A35 35 0 1 1 18 -40Z", GOLD)
    sleeves = sym(p("M112 170C190 220 240 330 262 470L330 640C260 640 200 560 178 440C160 380 130 330 106 320Z", "#dfe8dc") + line("M330 640C260 640 200 560 178 440", "#2f7f74", 7))
    lady = halo(0, -60, 380, .7) + g(sym(antler)) + dress + sleeves + face("#f7dcc0", "#dcaa86", "#6f3417", "#2c5a4c") + hair + band
    lady += at(moon, 0, 270, 1, turn=-90) + hand(238, 500, "#f7dcc0", 158) + hand(-238, 500, "#f7dcc0", -158)
    doe = beast("#fbf8ef", "#cbd5c6", "#4a5a50")
    r = random.Random(8)
    firs = lambda y, col, n, k: "".join(at(p("M0 -300L46 -190H22L74 -90H34L96 0H-96L-34 -90H-74L-22 -190H-46Z", col), x, y + r.uniform(0, 40), k * r.uniform(.8, 1.2)) for x in [i * W / n + r.uniform(-30, 30) for i in range(n + 1)])
    eagle = p("M0 0C40 -50 110 -70 190 -40C130 -34 90 -10 60 24C40 30 20 30 0 26Z", "#1d3330")
    return (sky((0, "#10312f"), (.45, "#3f7d6c"), (1, "#d7dca2")) + c(770, 250, 74, "#fbf3d4") + halo(770, 250, 220, .7)
            + ridge(620, 260, 140, "#5e9484", 21, "#eaf1e2") + firs(960, "#275a4c", 9, 1.05) + p("M0 1010H1000V1400H0Z", "#1b443a") + firs(1120, "#1b443a", 8, 1.15)
            + at(sym(eagle), 205, 250, .62, turn=-8) + at(sym(eagle), 330, 170, .4, turn=6) + at(lady, 500, 470, .86)
            + p("M0 1220C260 1170 520 1240 1000 1190V1400H0Z", "#14352c") + at(doe, 262, 1330, .74)
            + "".join(at(almonds(5, 4, 18, "#f4e6a8", i * 25, .5) + c(0, 0, 5, "#d9702b"), x, y) for i, (x, y) in enumerate(((620, 1290), (700, 1330), (790, 1280), (880, 1325), (120, 1345), (560, 1345)))), "#123a34", "#e6d59a")


def eliya():
    rays = "".join(g(p("M-16 0L0 -900L16 0Z", "#ffe9a6"), f'transform="rotate({a})" opacity="{.5 if i % 2 else .25}"') for i, a in enumerate(range(0, 360, 15)))
    coat = robe("#ece6da", "#8f8aa8", 158, 300, 720, 78)
    coat += p("M-80 432C-40 446 40 446 80 432V474C40 488 -40 488 -80 474Z", RED) + c(0, 460, 20, GOLD) + clasps(220, 4, 48, GOLD, 46)
    coat += line("M-296 846H296", RED, 20) + line("M-300 862H300", GOLD, 7)
    arm = p("M96 196C150 190 190 120 196 20C200 -90 150 -220 62 -330L20 -300C84 -200 120 -100 116 -10C112 60 90 100 60 146Z", "#ece6da")
    arm += p("M62 -330L20 -300L34 -276L78 -308Z", RED) + line("M116 -10C112 60 90 100 66 140", "#8f8aa8", 5)
    hands = at(p("M-6 60C-26 30 -30 -20 -8 -70C0 -84 10 -80 10 -66L12 60Z", "#e2b08a"), -10, -380, 1.1, turn=6) + at(p("M-6 60C-26 30 -30 -20 -8 -70C0 -84 10 -80 10 -66L12 60Z", "#c98f69"), 12, -380, 1.1, True, -6)
    cape = p("M-140 170C-260 330 -300 560 -390 740C-250 760 -160 700 -90 620ZM140 170C260 330 300 560 390 740C250 760 160 700 90 620Z", "#5a3f86")
    helm = p("M-94 -58C-96 -130 -50 -170 0 -224C50 -170 96 -130 94 -58C50 -84 -50 -84 -94 -58Z", GOLD) + p("M0 -224C50 -170 96 -130 94 -58C64 -74 32 -80 6 -80Z", "#a96d1c", 'opacity=".55"')
    helm += line("M-92 -64C-48 -90 48 -90 92 -64", "#fff0c0", 8)
    hair = sym(p("M74 -70C100 -20 112 50 116 130C96 130 86 80 82 40Z", "#f4efe4"))
    god = cape + sym(arm) + coat + hair + face("#e2b08a", "#b57a57", "#f4efe4", "#3a63b8", stern=True, lids="#4a2d25") + beard("#fbf7ee", "#cbc5d2", 260, 104) + helm + hands
    cliff = p("M250 1400L300 1200L268 1130L360 1040L640 1030L742 1130L700 1210L770 1400Z", "#3a3147") + p("M500 1035L640 1030L742 1130L700 1210L770 1400H560L600 1220L540 1140Z", "#241d31")
    cliff += line("M330 1100L420 1130L400 1230L460 1330", "#574a69", 7)
    return (sky((0, "#241a45"), (.55, "#5b3c82"), (1, "#d98a54")) + at(rays, 500, 150) + ridge(1240, 190, 120, "#38295a", 15, "#cdbfe0")
            + cloud(180, 300, 1.25, "#2d2350") + cloud(840, 330, 1.3, "#2d2350") + bolt(150, 330, 1.35) + bolt(820, 370, 1.5, turn=-8) + bolt(300, 380, .7, turn=6)
            + halo(500, 150, 300) + cliff + at(god, 500, 510, .72) + crow(806, 1185, .9, True) + p("M690 1255L770 1240L900 1250L1000 1235V1400H700Z", "#2b2338")
            + p("M0 1290L110 1250L220 1300L280 1400H0Z", "#2b2338"), "#2a1c50", "#f0c565")


def choppa():
    """Облик Чоппы не описан, поэтому показан обряд у его камня."""
    storm = "".join(cloud(x, y, k, col) for x, y, k, col in ((200, 210, 1.7, "#35414f"), (760, 190, 1.9, "#35414f"), (480, 170, 1.8, "#445263"),
                                                            (300, 310, 1.3, "#566678"), (730, 320, 1.4, "#566678"), (510, 300, 1.2, "#66788a")))
    r = random.Random(6)
    rain = "".join(line(f"M{x:.0f} {y:.0f}l-14 58", "#cfe3ea", 4, 'opacity=".5"') for x, y in ((r.uniform(70, 960), r.uniform(370, 880)) for _ in range(120)))
    stone = p("M330 1080L300 900L352 700L430 610L560 590L650 660L704 860L690 1080Z", "#8b8f8c") + p("M560 590L650 660L704 860L690 1080H560L590 880L530 720Z", "#5f6664")
    stone += line("M352 700L440 760L420 900M590 880L650 900M530 720L560 590", "#474e4e", 6)
    stone += at(line("M0 0m-56 0a56 56 0 1 0 112 0a56 56 0 1 0 -112 0M0 -56V56M-56 0H56", CREAM, 9) , 470, 850, .9) + at(hornpair(80, CREAM, 11), 470, 1010)
    kid = beast("#b9b4ab", "#8b857c", "#3b3330") + p("M176 -484C166 -540 136 -580 92 -596C120 -556 134 -520 150 -470Z", "#4b4038") + p("M258 -396C258 -372 250 -350 240 -338C234 -360 232 -376 236 -396Z", "#e2ddd4")
    kid += line("M-60 -290C-50 -250 -56 -210 -50 -176M40 -300C50 -260 46 -220 50 -178", GOLD, 7)

    def dancer(coat, woman, k):
        head = p("M-30 -330C-34 -372 34 -372 30 -330L26 -300H-26Z", "#d9a27c" if not woman else "#f0cba8")
        if woman:
            top = p("M-34 -330C-40 -392 40 -392 34 -330C52 -280 56 -230 50 -190H-50C-56 -230 -52 -280 -34 -330Z", CREAM)
            return at(p("M-34 -286H34C46 -220 40 -190 46 -160C70 -90 92 -40 100 0H-100C-92 -40 -70 -90 -46 -160C-40 -190 -46 -220 -34 -286Z", coat) + top + p("M-90 -26H90L98 0H-98Z", GOLD), 0, 0, k)
        cap = p("M-32 -340H32L27 -312H-27Z", "#2a2020") + p("M-42 -334C-46 -360 -44 -388 -36 -398C-12 -406 12 -406 36 -398C44 -388 46 -360 42 -334C16 -326 -16 -326 -42 -334Z", "#5b463a")
        legs = p("M-30 -110L-54 0H-20L0 -90L20 0H54L30 -110Z", "#2a2020")
        return at(legs + p("M-40 -292H40C52 -230 36 -200 38 -180C56 -130 64 -100 68 -78H-68C-64 -100 -56 -130 -38 -180C-36 -200 -52 -230 -40 -292Z", coat) + head + cap + p("M-39 -186H39V-168H-39Z", GOLD), 0, 0, k)
    xs = [95, 230, 365, 500, 635, 770, 905]
    ys = [1190, 1258, 1300, 1318, 1300, 1258, 1190]
    cols = ["#a8301f", "#2f5d7c", "#7c3f6d", "#c8752c", "#23633a", "#a8301f", "#2f5d7c"]
    ring = "".join(line(f"M{xs[i]+22} {ys[i]-215}Q{(xs[i]+xs[i+1])/2:g} {(ys[i]+ys[i+1])/2-128:g} {xs[i+1]-22} {ys[i+1]-215}", "#e0b08c", 17) for i in range(6))
    ring += line("M-10 1010Q30 1060 73 975M927 975Q970 1060 1010 1010", "#e0b08c", 17)
    ring += "".join(at(dancer(cols[i], i % 2 == 1, .82), xs[i], ys[i]) for i in range(7))
    return (sky((0, "#1b2430"), (.4, "#56707e"), (.75, "#c5bb85"), (1, "#7f8c4b")) + ridge(960, 230, 130, "#5d7470", 31, "#e6e8e0") + bolt(228, 330, 1.7, turn=8) + bolt(792, 330, 1.7, turn=-14)
            + halo(500, 480, 330, .6) + storm + rain + p("M0 1010C240 950 700 950 1000 1010V1400H0Z", "#6f7f3f") + stone + at(kid, 485, 624, .56)
            + p("M0 1230C300 1180 700 1180 1000 1230V1400H0Z", "#55672f") + ring, "#26323d", "#e2cf95")


def debet():
    wheel = c(0, 0, 330, "none", f'stroke="#c98a2c" stroke-width="42"') + c(0, 0, 330, "none", 'stroke="#ffd873" stroke-width="8"')
    wheel += "".join(g(p("M-13 -60L-9 -312H9L13 -60Z", "#b97a1e"), f'transform="rotate({a})"') for a in range(15, 360, 30))
    wings = sym(at(wing("#ffdf9b", "#e0862f", "#9c4a1c"), 230, 120, 1.05, turn=6))
    body = robe("#3c2a3a", "#1b1320", 232, 280, 820, 200)
    apron = p("M-120 250C-60 270 60 270 120 250L150 960H-150Z", "#8a4b28") + p("M40 262C80 260 100 256 120 250L150 960H50Z", "#5c2d18", 'opacity=".7"') + line("M-118 254L-84 140M118 254L84 140", "#8a4b28", 22)
    apron += at(hornpair(120, GOLD, 12), 0, 470)
    gold = "#f5bd45"
    up = p("M160 160C240 170 320 110 356 10L300 -40C276 40 230 80 150 90Z", "#3c2a3a") + p("M356 10L300 -40L316 -96C350 -100 384 -70 392 -30Z", gold)
    hammer = at(p("M-11 -160H11V150H-11Z", "#6d4426") + p("M-88 -232H70L88 -214V-150H-88Z", "#aab0ba") + p("M-88 -176H88V-150H-88Z", "#6b727e"), 350, -100, .95, turn=-12) + hand(352, -80, gold, -8, 1.15)
    down = p("M-160 160C-250 220 -300 330 -276 440L-196 452C-206 380 -190 320 -150 290Z", "#3c2a3a") + p("M-276 440L-196 452C-186 510 -150 556 -110 580L-150 630C-220 590 -266 520 -276 440Z", gold)
    hair = sym(p("M0 -122C60 -126 104 -90 104 -10C108 40 112 90 104 130C88 110 84 60 80 10C70 -40 40 -70 0 -76Z", "#7c2f16"))
    band = p("M-92 -56C-46 -84 46 -84 92 -56V-82C46 -112 -46 -112 -92 -82Z", RED)
    head = halo(0, 0, 260) + face(gold, "#c9801f", "#7c2f16", "#4a1f10", "#a34a20", stern=True) + beard("#a8431d", "#6b220e", 290, 118) + hair + band
    tongs = line("M-150 610L70 690M-136 582L76 672", "#8b93a0", 13)
    blade = p("M20 668L330 640L372 660L330 690L20 704Z", "#ffef9e")
    anvil = p("M-120 720H250C290 720 330 740 360 772H180C170 830 190 860 240 890V930H-90V890C-40 860 -30 820 -40 780C-90 780 -120 760 -120 720Z", "#4a505c") + p("M-120 720H250C290 720 330 740 360 772H300C260 748 220 742 -120 744Z", "#8b93a0")
    r = random.Random(2)
    sparks = "".join(line(f"M{a*.35:.0f} {b*.35:.0f}L{a:.0f} {b:.0f}", r.choice(("#fff3b8", "#ffb84a", "#ff8a35")), r.choice((4, 6, 8))) for a, b in
                     ((math.cos(t) * q, -abs(math.sin(t)) * q) for t, q in ((r.uniform(.15, 3), r.uniform(60, 280)) for _ in range(44))))
    return (sky((0, "#1d1030"), (.5, "#6d2431"), (1, "#e2792f")) + stars(70, 14, 600) + at(wings + halo(0, 0, 420, .5) + wheel, 500, 440, .95)
            + at(body + apron + head + down + up + hammer, 500, 450, .9) + "".join(cloud(x, 1330, k, "#4a1a2a") for x, k in ((130, 1.5), (880, 1.5)))
            + halo(610, 1060, 330) + at(tongs + blade + anvil, 480, 440, .92) + at(sparks, 640, 1055) + p("M0 1290C300 1250 700 1250 1000 1290V1400H0Z", "#25101f"), "#3a1420", "#f0b04c")


def water():
    bow = "".join(c(0, 0, 330 - i * 17, "none", f'stroke="{col}" stroke-width="18"') for i, col in enumerate(("#c8452f", "#e08a34", "#ecc454", "#6fa55e", "#4c93b8", "#585aa3")))
    r = random.Random(17)
    side = p("M0 -118C60 -122 108 -84 112 -4C118 120 230 210 300 420C370 640 460 760 560 1000H150C190 760 150 420 92 220C70 130 84 40 66 -20C48 -66 20 -78 0 -82Z", "#2c6fa8")
    side += "".join(line(f"M{88+i*5} {20+i*14}C{104+i*14} 200 {150+i*28} 330 {170+i*36} 520C{200+i*36} 700 {190+i*62} 860 {190+i*60} 1000", ("#8cc7e0", "#1c4d85", "#5fa6cf")[i % 3], 7) for i in range(7))
    dress = robe("#d8ecea", "#5fa3a8", 156, 300, 850, 118)
    dress += "".join(line(f"M{-270+j*8} {900-j*62}q34 -34 68 0t68 0t68 0t68 0t68 0t68 0t68 0" if j < 1 else
                          f"M{-240+j*22} {900-j*62}" + "q30 -30 60 0" + "t60 0" * (7 - j), "#2f8296", 7) for j in range(4))
    dress += p("M-120 446C-50 466 50 466 120 446V480C50 500 -50 500 -120 480Z", "#e9eef0") + "".join(c(x, 474, 9, "#2f8296") for x in (-80, -40, 0, 40, 80))
    neck = "".join(c(math.cos(t) * 78, 142 + math.sin(t) * 62, 10, "#ffffff") for t in [i * math.pi / 10 for i in range(11)])
    sleeves = sym(p("M112 172C190 230 236 330 246 440L176 462C168 400 140 350 104 330Z", "#d8ecea") + p("M246 440L176 462L172 440L240 418Z", "#2f8296"))
    drop = p("M0 -46C20 -12 34 6 34 26C34 48 18 60 0 60C-18 60 -34 48 -34 26C-34 6 -20 -12 0 -46Z", "#8cd0e6") + p("M-14 20C-16 36 -6 46 4 48", "none", 'stroke="#fff" stroke-width="6" stroke-linecap="round"')
    lady = halo(0, -10, 380, .8) + at(bow, 0, -10) + sym(side) + dress + sleeves + neck + face("#fdf3ea", "#d5dbe4", "#1c4d85", "#1c6f8f", "#b9525a")
    lady += sym(p("M0 -124C64 -126 106 -84 112 -4C116 60 118 110 128 160C100 150 88 90 84 20C74 -36 44 -66 0 -78Z", "#2c6fa8") + line("M30 -112C80 -90 98 -40 106 90", "#8cc7e0", 6))
    lady += p("M-88 -64C-40 -104 40 -104 88 -64C60 -74 30 -78 0 -78C-30 -78 -60 -74 -88 -64Z", "#e9eef0") + c(0, -92, 11, "#4fb3cf")
    lady += hand(216, 462, "#fdf3ea", 160) + hand(-216, 462, "#fdf3ea", -160)
    fish = p("M-90 0C-50 -44 40 -44 84 -6L126 -34V34L84 6C40 44 -50 44 -90 0Z", "#e9d9b0") + "".join(c(x, y, 6, RED) for x, y in ((-20, -10), (10, 8), (34, -12), (-4, 14))) + c(-62, -6, 6, INK)
    waves = lambda y, col, a: p(f"M-40 {y}" + f"q35 -{a} 70 0t70 0" * 8 + f"V1400H-40Z", col)
    drops = "".join(at(drop, r.uniform(90, 910), r.uniform(330, 900), r.uniform(.16, .34)) for _ in range(34))
    return (sky((0, "#355c7d"), (.5, "#8fb8c4"), (1, "#e4e3c4")) + ridge(760, 360, 170, "#5c7f92", 41, "#f5f5ef") + ridge(980, 190, 120, "#3f6a6a", 19) + drops
            + at(lady, 500, 430, .9) + waves(1170, "#2a7694", 26) + at(fish, 250, 1225, .8) + at(fish, 770, 1262, .9, True)
            + waves(1262, "#1d5a7c", 30) + waves(1330, "#123f60", 26), "#123f5c", "#cfe6e2")


def aymush():
    way = p("M80 120C300 260 330 420 560 520C760 600 860 640 960 800L900 850C780 700 640 690 480 620C270 530 220 340 40 220Z", "#e8e6ff", 'opacity=".2" filter="url(#soft)"')
    r = random.Random(23)
    pts = []
    for i in range(170):
        t = r.random()
        x = 60 + 860 * t
        pts.append(c(x + r.gauss(0, 26), 150 + 640 * t + math.sin(t * 6) * 40 + r.gauss(0, 34), r.choice((2, 3, 4, 5)), "#fff6dc"))
    sheep = p("M-60 10C-86 4 -86 -34 -58 -38C-56 -62 -20 -66 -10 -50C6 -70 40 -62 42 -42C66 -40 70 -4 46 8C30 20 -40 22 -60 10Z", "#f7f2e6") + p("M44 -46C62 -56 84 -44 86 -26C76 -14 56 -16 46 -26Z", "#4a3b38") + line("M-38 14V34M-16 16V36M14 16V36M34 12V32", "#4a3b38", 7)
    curl = "M0 0a9 9 0 1 1 -9 -9a19 19 0 1 1 -19 19"
    curls = "".join(at(line(curl, "#cfc2a6", 6), x + (24 if j % 2 else 0), y, 1.05, turn=r.uniform(-25, 25)) for j, y in enumerate(range(-105, 130, 46))
                    for x in range(-180, 190, 56) if (x / 215) ** 2 + (y / 160) ** 2 < .95)
    wool = p("M-236 40C-270 -10 -250 -80 -200 -96C-190 -150 -120 -176 -80 -150C-40 -186 30 -186 64 -152C120 -176 190 -140 196 -90C246 -60 250 20 214 56C210 120 150 150 100 136C60 170 -20 172 -56 144C-110 170 -180 150 -190 106C-226 100 -244 70 -236 40Z", "#fbf7ec")
    neck = p("M90 -120C110 -240 150 -300 220 -330L330 -210C290 -120 260 -40 200 50Z", "#fbf7ec")
    head = p("M190 -330C220 -386 290 -390 330 -350C366 -316 420 -268 430 -232C430 -204 396 -196 366 -204C320 -210 270 -190 230 -220Z", "#fffdf5")
    head += p("M430 -232C430 -204 396 -196 366 -204C320 -210 270 -190 230 -220C290 -222 370 -226 430 -232Z", "#ddd2bb") + p("M326 -318C340 -330 358 -322 360 -308C348 -300 334 -306 326 -318Z", INK) + c(416, -246, 7, "#8a6f5c")
    spiral = "M262 -362C200 -440 60 -420 50 -300C42 -200 140 -150 206 -190C262 -224 250 -306 194 -312C150 -316 128 -276 150 -252"
    horn = line(spiral, "#b4761c", 58) + line(spiral, "#f2b93f", 46) + line(spiral, "#ffe08a", 10, 'stroke-dasharray="4 26"')
    ram = halo(110, -160, 460, .8) + wool + neck + curls + "".join(at(line(curl, "#cfc2a6", 6), x, y, .9) for x, y in ((270, -120), (236, -72), (292, -168))) + head + g(line(spiral, "#ffd873", 60), 'filter="url(#glow)" opacity=".7"') + horn
    far = [(170, 1008, .62), (275, 990, .5), (720, 985, .5), (830, 1002, .62), (905, 990, .48), (80, 990, .5)]
    waves = lambda y, col, a, o=1: p(f"M-40 {y}" + f"q35 -{a} 70 0t70 0" * 8 + "V1400H-40Z", col, f'opacity="{o}"')
    rings = "".join(f'<ellipse cx="480" cy="1190" rx="{q}" ry="{q*.16:g}" fill="none" stroke="#bcd8ea" stroke-width="6" opacity="{o}"/>' for q, o in ((280, .9), (350, .6), (430, .35)))
    return (sky((0, "#0d1236"), (.6, "#33508a"), (1, "#7fa3b8")) + stars(90, 33, 800) + way + "".join(pts) + c(760, 260, 92, "#fbf3d4") + halo(760, 260, 270, .8) + c(735, 240, 14, "#eadfb6") + c(790, 285, 20, "#eadfb6")
            + ridge(900, 300, 150, "#5a75a8", 27, "#eef2f8") + p("M0 990C200 950 420 1000 1000 965V1100H0Z", "#1e3d3c") + "".join(at(sheep, x, y, k, x > 500) for x, y, k in far)
            + p("M0 1050H1000V1400H0Z", "#1d3f6c") + g(p("M690 1060H830L900 1400H620Z", "#fbf3d4", 'opacity=".22" filter="url(#soft)"')) + at(ram, 450, 1045, 1.02) + rings + waves(1200, "#1b3a66", 20, .93)
            + waves(1270, "#152f56", 24) + waves(1335, "#0f2343", 24), "#141c48", "#efc765")


GODS = {"teyri": teyri, "umay": umay, "apsaty": apsaty, "baydymat": baydymat, "eliya": eliya, "choppa": choppa,
        "debet": debet, "water": water, "aymush": aymush}


def svg(draw):
    body, main, light = draw()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>{DEFS}</defs>'
            f'<g filter="url(#edge)">{body}{frame(main, light)}</g>'
            f'<rect width="{W}" height="{H}" filter="url(#wool)" opacity=".28"/><rect width="{W}" height="{H}" filter="url(#grain)" opacity=".3"/></svg>')


def render(name, out):
    """Снимок SVG в браузере; путь к Chromium можно задать в переменной CHROMIUM."""
    from PIL import Image
    chromium = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = Path(tmp, "god.html"), Path(tmp, "god.png")
        page.write_text(f'<!doctype html><meta charset="utf-8"><body style="margin:0;overflow:hidden">{svg(GODS[name])}', encoding="utf-8")
        subprocess.run([chromium, "--headless", "--no-sandbox", "--hide-scrollbars", f"--window-size={W},{H}", f"--user-data-dir={tmp}/profile",
                        f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True)
        Image.open(shot).convert("RGB").save(out / f"god_{name}.webp", quality=84, method=5)


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda name: render(name, OUT), sys.argv[1:] or list(GODS)))
