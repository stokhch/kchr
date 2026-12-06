import numpy as np
from PIL import Image, ImageFilter
import sys, os
W, H = 1200, 680
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/pics/out'
os.makedirs(OUT, exist_ok=True)

def col(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)

def fbm1(n, seed, octaves=7, rough=.55):
    rng = np.random.default_rng(seed); out = np.zeros(n); amp = 1; tot = 0
    for o in range(octaves):
        k = 2 ** (o + 2); pts = rng.uniform(-1, 1, k + 2)
        x = np.linspace(0, k, n); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f)
        out += amp * (pts[i] * (1 - f) + pts[i + 1] * f); tot += amp; amp *= rough
    return out / tot

def fbm2(h, w, seed, scale=8, octaves=5):
    rng = np.random.default_rng(seed); out = np.zeros((h, w)); amp = 1; tot = 0
    for o in range(octaves):
        s = scale * 2 ** o; g = rng.uniform(-1, 1, (s + 1, s + 1))
        im = Image.fromarray(((g + 1) * 127.5).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * (np.asarray(im, float) / 127.5 - 1); tot += amp; amp *= .5
    return out / tot

class Pic:
    def __init__(s, top, bot, seed=1):
        s.seed = seed; s.rng = np.random.default_rng(seed)
        t = np.linspace(0, 1, H)[:, None, None]
        s.a = (col(top) * (1 - t) + col(bot) * t) * np.ones((H, W, 3))
        s.Y, s.X = np.mgrid[0:H, 0:W]
    def sun(s, x, y, r, c='#fff1c9', glow=.5):
        d = np.hypot(s.X - x, s.Y - y)
        g = np.exp(-(d / (r * 5)) ** 2) * glow
        s.a = s.a * (1 - g[..., None]) + col(c) * g[..., None]
        m = np.clip(r - d + 1, 0, 1)
        s.a = s.a * (1 - m[..., None]) + col(c) * m[..., None]
    def stars(s, n=160):
        for _ in range(n):
            x, y = s.rng.integers(0, W), s.rng.integers(0, int(H * .5))
            b = s.rng.uniform(.4, 1); s.a[y, x] = s.a[y, x] * (1 - b) + 255 * b
    def ridge(s, base, peaks, c, seed, detail=.06, snow=None, snowc='#f4f7fb', shade=True):
        x = np.linspace(0, 1, W); y = np.full(W, base, float)
        for px, ph, pw in peaks:
            y = np.minimum(y, base - ph * np.clip(1 - np.abs(x - px) / pw, 0, 1) ** 1.15)
        y = y + fbm1(W, seed, 8, .62) * detail * 1.1
        prof = y * H
        m = s.Y >= prof[None, :]
        cc = col(c)
        if shade:
            n = fbm2(H, W, seed + 7, 24, 5)
            slope = np.gradient(np.convolve(np.pad(prof,15,mode='edge'),np.ones(31)/31,'valid'))[None, :] * np.ones((H, 1))
            lit = np.clip(.85 + .25 * np.tanh(-slope / 3) + .12 * n, .55, 1.2)
            layer = cc[None, None, :] * lit[..., None]
        else:
            layer = cc * np.ones((H, W, 3))
        if snow is not None:
            n = fbm2(H, W, seed + 3, 30, 5)
            depth = (s.Y - prof[None, :]) / H
            lim = base * H - snow * H * 1.2
            thick = np.clip((lim - prof[None, :]) / H, 0, None) * 1.6 + .012 * n
            sm = depth < thick
            snowlit = col(snowc) * np.clip(.82 + .3 * np.tanh(-np.gradient(np.convolve(np.pad(prof,15,mode='edge'),np.ones(31)/31,'valid'))[None, :] / 2) + .1 * n, .6, 1.05)[..., None]
            layer = np.where(sm[..., None], snowlit, layer)
        s.a = np.where(m[..., None], layer, s.a)
        return prof
    def haze(s, y0, y1, c, k=.35):
        t = np.clip((s.Y - y0) / max(1, y1 - y0), 0, 1); t = (1 - abs(2 * t - 1)) * k
        s.a = s.a * (1 - t[..., None]) + col(c) * t[..., None]
    def firs(s, prof_y, c, n=120, hmin=18, hmax=46, seed=0, xr=(0, 1)):
        rng = np.random.default_rng(seed); cc = col(c)
        for _ in range(n):
            x = int(rng.uniform(*xr) * W); y = int(prof_y(x) if callable(prof_y) else prof_y) + rng.integers(-4, 14)
            h = rng.uniform(hmin, hmax); w = h * .32
            m = (s.Y <= y) & (s.Y >= y - h) & (np.abs(s.X - x) <= w * (s.Y - (y - h)) / h)
            s.a[m] = cc * rng.uniform(.75, 1.1)
    def rect(s, x0, y0, x1, y1, c):
        s.a[int(y0):int(y1), int(x0):int(x1)] = col(c)
    def ell(s, cx, cy, rx, ry, c, half=False):
        m = ((s.X - cx) / rx) ** 2 + ((s.Y - cy) / ry) ** 2 <= 1
        if half: m &= s.Y <= cy
        s.a[m] = col(c)
    def poly(s, pts, c):
        from PIL import ImageDraw
        im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon(pts, fill=255)
        m = np.asarray(im) > 0; s.a[m] = col(c)
    def water(s, y0, c, mirror_from=None, k=.55):
        hgt = H - y0
        src = s.a[max(0, y0 - hgt):y0][::-1].copy()
        if src.shape[0] < hgt: src = np.concatenate([src, np.repeat(src[-1:], hgt - src.shape[0], 0)])
        rip = fbm2(hgt, W, s.seed + 11, 60, 3)
        shift = (rip * 8).astype(int)
        xs = np.clip(np.arange(W)[None, :] + shift, 0, W - 1)
        refl = src[np.arange(hgt)[:, None], xs]
        t = np.linspace(.35, .8, hgt)[:, None, None]
        s.a[y0:] = refl * (1 - k) + col(c) * k * t + refl * 0 + col(c) * 0
        s.a[y0:] = refl * (1 - t) + col(c) * t
        s.a[y0:y0 + 2] = s.a[y0:y0 + 2] * .6 + 255 * .4
    def fall(s, x, y0, y1, w, seed=5):
        n = fbm2(H, W, seed, 80, 3)
        for y in range(int(y0), int(y1)):
            ww = w * (1 + .6 * (y - y0) / (y1 - y0))
            xs = slice(int(x - ww), int(x + ww))
            v = np.clip(.75 + .35 * n[y, xs], 0, 1)[:, None]
            s.a[y, xs] = s.a[y, xs] * (1 - v) + np.array([235, 242, 248]) * v
        s.ell(x, y1 + 6, w * 3.2, 14, '#e9f1f6')
    def finish(s, name, grade=('#1d2a4a', '#f3e2bf'), mix=.28, grain=7):
        a = s.a.copy()
        lum = (a @ np.array([.3, .59, .11]))[..., None] / 255
        duo = col(grade[0]) * (1 - lum) + col(grade[1]) * lum
        a = a * (1 - mix) + duo * mix
        a += np.random.default_rng(s.seed).normal(0, grain, a.shape)
        d = np.hypot((s.X - W / 2) / W, (s.Y - H / 2) / H)
        a *= np.clip(1.08 - d ** 2 * 1.1, .6, 1)[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.SMOOTH)
        im.save(f'{OUT}/{name}.webp', quality=72, method=6)
        return im

def dombay():
    p = Pic('#6f93bf', '#e9dcc4', 11); p.sun(980, 120, 26, glow=.35)
    p.ridge(.62, [(.18, .30, .18), (.42, .46, .14), (.55, .38, .1), (.8, .33, .2)], '#7d8fa8', 21, detail=.10, snow=.16)
    p.haze(300, 420, '#dfe6ee', .4)
    pr = p.ridge(.74, [(.1, .12, .3), (.7, .15, .35)], '#3b5a4a', 22, detail=.05)
    p.firs(lambda x: pr[x], '#233c30', 260, 14, 40, 3)
    p.ridge(.9, [(.4, .06, .5)], '#2a3f33', 23, detail=.03)
    p.finish('dombay')
def arkhyz():
    p = Pic('#0f1834', '#47507a', 12); p.stars(260); p.sun(860, 140, 18, '#f6ead0', .25)
    p.ridge(.64, [(.25, .36, .2), (.6, .28, .18), (.9, .32, .2)], '#4b5878', 31, detail=.09, snow=.12, snowc='#c9d4e6')
    p.haze(330, 460, '#5f6890', .35)
    pr = p.ridge(.78, [(.75, .16, .22), (.2, .08, .3)], '#1e2a3c', 32, detail=.04)
    x0 = int(.75 * W); y0 = pr[x0]
    p.rect(x0 - 34, y0 - 60, x0 + 34, y0 + 10, '#d9d4c8'); p.ell(x0, y0 - 60, 34, 34, '#e8e3d6', half=True)
    p.rect(x0 - 3, y0 - 96, x0 + 3, y0 - 62, '#c9a24a')
    p.firs(lambda x: pr[x] + 10, '#121b28', 200, 14, 38, 4)
    p.finish('arkhyz', grade=('#0f1834', '#f1e4c8'), mix=.2)
def teberda():
    p = Pic('#9fb9d2', '#eef0ea', 13)
    p.ridge(.5, [(.3, .28, .25), (.72, .34, .2)], '#7f96a6', 41, detail=.08, snow=.1)
    p.haze(240, 360, '#e4ebef', .4)
    pr = p.ridge(.6, [(.1, .1, .25), (.9, .12, .25)], '#3f6150', 42, detail=.05)
    p.firs(lambda x: pr[x], '#20392c', 320, 16, 44, 5)
    p.water(int(.66 * H), '#2c4c5a')
    p.finish('teberda')
def cherkessk():
    p = Pic('#f0c890', '#f6ead4', 14); p.sun(260, 300, 36, '#fff3d6', .6)
    p.ridge(.66, [(.5, .06, .6)], '#c9b596', 51, detail=.03)
    base = int(.66 * H)
    x = 760; p.rect(x - 70, base - 70, x + 70, base, '#5b5148'); p.ell(x, base - 70, 52, 52, '#5b5148', half=True)
    for mx in (x - 110, x + 110):
        p.rect(mx - 6, base - 170, mx + 6, base, '#5b5148'); p.poly([(mx - 9, base - 170), (mx + 9, base - 170), (mx, base - 200)], '#5b5148')
    p.rect(x - 2, base - 146, x + 2, base - 120, '#5b5148')
    pr = p.ridge(.7, [(.1, .05, .2)], '#4c5a3e', 52, detail=.02)
    p.firs(lambda x: pr[x] + 4, '#3c4a30', 90, 20, 50, 6, (0, .45))
    p.water(int(.74 * H), '#7b6a5a')
    p.finish('cherkessk', grade=('#3a2a2a', '#fbe8c6'), mix=.22)
def falls():
    p = Pic('#7e9a8e', '#cfd8cf', 15)
    p.ridge(.2, [], '#4c6658', 61, detail=.2)
    p.fall(600, 150, 560, 16, 61)
    p.ridge(.84, [(.5, .1, .6)], '#2e4438', 62, detail=.05)
    p.fall(600, 520, 600, 30, 62)
    p.firs(int(.84 * H), '#1d3226', 140, 30, 90, 7, (0, .38)); p.firs(int(.84 * H), '#1d3226', 140, 30, 90, 8, (.62, 1))
    p.finish('falls', grade=('#16302a', '#eef1e4'), mix=.25)
def lakes():
    p = Pic('#8fb4d0', '#e6efe9', 16)
    p.ridge(.42, [(.4, .22, .3), (.8, .26, .2)], '#8a9aa6', 71, detail=.08, snow=.09)
    pr = p.ridge(.55, [(.1, .12, .25), (.95, .14, .25)], '#2f4d3f', 72, detail=.05)
    p.firs(lambda x: pr[x], '#1a3328', 340, 22, 64, 9)
    p.water(int(.62 * H), '#2f7f82')
    p.finish('lakes', grade=('#103038', '#e9f3ec'), mix=.22)
def temple():
    p = Pic('#d2b48c', '#f3e6cf', 17); p.sun(900, 200, 30, '#fff1d0', .45)
    p.ridge(.56, [(.2, .2, .3), (.85, .16, .3)], '#9c8d7f', 81, detail=.08)
    p.haze(280, 400, '#efe2cc', .35)
    pr = p.ridge(.72, [(.48, .2, .2)], '#5d5a48', 82, detail=.04)
    x = int(.48 * W); y = int(pr[x]) + 6
    p.rect(x - 60, y - 70, x + 60, y, '#6b5446'); p.poly([(x - 66, y - 70), (x + 66, y - 70), (x, y - 100)], '#5a463b')
    p.rect(x - 22, y - 140, x + 22, y - 90, '#6b5446'); p.poly([(x - 26, y - 140), (x + 26, y - 140), (x, y - 168)], '#5a463b')
    p.rect(x - 2, y - 192, x + 2, y - 166, '#3e3028'); p.rect(x - 10, y - 184, x + 10, y - 180, '#3e3028')
    p.firs(lambda x: pr[x] + 12, '#3a3b2c', 120, 16, 40, 10)
    p.finish('temple', grade=('#3b2620', '#f8e9cc'), mix=.25)
def elbrus():
    p = Pic('#f1b98a', '#f7e3c6', 18); p.sun(160, 150, 30, '#fff4dc', .55)
    p.ridge(.58, [(.48, .34, .26), (.66, .31, .2)], '#a99aa8', 91, detail=.06, snow=.1, snowc='#fff5ea')
    p.haze(300, 420, '#f3dcc4', .35)
    p.ridge(.8, [(.2, .1, .4), (.8, .08, .4)], '#7b7f63', 92, detail=.04, shade=True)
    p.ridge(.92, [(.5, .04, .6)], '#55603f', 93, detail=.02)
    p.finish('elbrus', grade=('#3b2a3a', '#fff0d6'), mix=.22)
def ratan():
    p = Pic('#24305a', '#c99a7a', 19); p.sun(1000, 520, 24, '#ffd8a8', .5)
    p.ridge(.6, [(.3, .14, .4), (.8, .12, .3)], '#3e3f5c', 101, detail=.05, shade=False)
    p.ridge(.66, [], '#6b6a62', 102, detail=.01)
    cx, cy, rx, ry = 600, 520, 420, 90
    for k in range(64):
        t = 2 * np.pi * k / 64
        x, y = cx + rx * np.cos(t), cy + ry * np.sin(t)
        h = 26 + 6 * np.sin(t)
        p.rect(x - 5, y - h, x + 5, y, '#d9d3c6' if np.sin(t) > 0 else '#a8a397')
    p.finish('ratan', grade=('#1d2a4a', '#ffe7c8'), mix=.2)
for f in (dombay, arkhyz, teberda, cherkessk, falls, lakes, temple, elbrus, ratan):
    f(); print(f.__name__)
