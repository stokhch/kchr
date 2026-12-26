"""Слои для живого первого экрана главной (assets/hero.js).

Запуск из корня репозитория после замены фото: python scripts/hero_layers.py (нужны numpy и Pillow).
Из assets/images/elbrus_flowers.webp получаются:
  hero_sky.webp           где на фото чистое небо (непрозрачно), а где горы и облака (прозрачно);
  hero_cloud1..3.webp     облака с этого же фото, отделённые от неба.
Для другого фото нужно заново обвести RIDGE и CLOUDS (координаты в пикселях исходника).
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DIR = Path(__file__).resolve().parent.parent / "assets/images"
# Линия гор слева направо
RIDGE = [(0, 307), (40, 302), (73, 289), (137, 269), (220, 270), (293, 265), (373, 270), (427, 274), (460, 274),
         (520, 260), (600, 240), (693, 213), (787, 180), (857, 150), (967, 103), (1032, 78), (1086, 81), (1169, 97),
         (1212, 82), (1265, 73), (1299, 75), (1352, 93), (1445, 133), (1539, 177), (1619, 203), (1759, 207),
         (1819, 225), (1892, 253), (1965, 267), (2125, 293), (2172, 291)]
CLOUDS = [(1836, 156, 2066, 262), (140, 182, 350, 268), (190, 0, 690, 146)]
SKY_H = 320  # ниже этой строки неба нет


def main():
    photo = Image.open(DIR / "elbrus_flowers.webp").convert("RGB")
    a = np.asarray(photo.crop((0, 0, photo.width, SKY_H))).astype(np.float32)
    above = Image.new("L", (photo.width, SKY_H), 0)
    ImageDraw.Draw(above).polygon([(0, 0), *[(x, y + 3) for x, y in RIDGE], (photo.width, 0)], fill=255)
    inside = np.asarray(above) > 0

    # Цвет чистого неба в каждой строке: самые синие точки, сглаженные по высоте
    blue = a[..., 2] - a[..., 0]
    sky = np.zeros((SKY_H, 3), np.float32)
    for y in range(SKY_H):
        row = inside[y]
        if row.sum() < 60:
            sky[y] = sky[y - 1]
            continue
        sky[y] = np.median(a[y][row & (blue[y] >= np.percentile(blue[y][row], 65))], axis=0)
    pad = np.pad(sky, ((12, 12), (0, 0)), "edge")
    sky = np.stack([np.convolve(pad[:, c], np.ones(25) / 25, "valid") for c in range(3)], 1)[:, None]

    part = np.clip((blue / (sky[..., 2] - sky[..., 0]) - .1) / .78, 0, 1)  # доля неба в точке
    clear = part * np.clip((a[..., 2] - 115) / 35, 0, 1)  # тёмные склоны тоже синеватые, но небо светлее
    mask = Image.fromarray((clear * np.asarray(above.filter(ImageFilter.GaussianBlur(1)))).astype(np.uint8))
    out = Image.new("RGBA", mask.size, "white")
    out.putalpha(mask)
    out.resize((photo.width * 3 // 4, SKY_H * 3 // 4), Image.LANCZOS).save(DIR / "hero_sky.webp", quality=60, alpha_quality=80, method=6)

    # облако берём с запасом выше гор, чтобы не прихватить снег
    clean = np.asarray(above.filter(ImageFilter.MinFilter(19))) > 0
    clean[:10] = True
    for i, (l, t, r, b) in enumerate(CLOUDS, 1):
        alpha = np.where(clean, 1 - part, 0)[t:b, l:r]
        alpha = np.clip((alpha - .06) / .8, 0, 1)
        color = (a[t:b, l:r] - (1 - alpha[..., None]) * sky[t:b]) / np.maximum(alpha[..., None], .25)
        h, w = alpha.shape
        # края вырезки сходят на нет
        x, y = np.linspace(-1, 1, w)[None], np.linspace(-1, 1, h)[:, None]
        alpha = alpha * np.clip((1 - np.maximum(np.abs(x), np.abs(y))) / .18, 0, 1)
        rgba = np.dstack([np.clip(color, 150, 255), alpha * 255]).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(DIR / f"hero_cloud{i}.webp", quality=80, method=6)


if __name__ == "__main__":
    main()
