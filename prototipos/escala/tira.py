"""Enseña los gestos del humano en tiras, ampliados. Uso: python tira.py <destino.png> [gesto]"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import cuerpo

if __name__ == "__main__":
    which = sys.argv[2] if len(sys.argv) > 2 else "walk"
    rows = [getattr(cuerpo, which)(v) for v in (0, 1, 2)]
    jobs = [(v, q) for v, row in enumerate(rows) for q, _ in row]
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(cuerpo.render, jobs))
    Z, n = int(sys.argv[3]) if len(sys.argv) > 3 else 2, max(map(len, rows))
    half, up, down = (26, 62, 8) if which != "strike" else (46, 76, 14)
    half, up, down = (round(v * 1.0) for v in (half, up, down))
    sheet = Image.new("RGB", (n * half * 2 * Z, 3 * (up + down) * Z), (70, 60, 56))
    k = 0
    for v, row in enumerate(rows):
        for i in range(len(row)):
            a = got[k]; k += 1
            cx, cy = cuerpo.CX, cuerpo.CY
            im = Image.fromarray(a, "RGBA").crop((cx - half, cy - up, cx + half, cy + down)).resize((half * 2 * Z, (up + down) * Z), Image.NEAREST)
            sheet.paste(im, (i * half * 2 * Z, v * (up + down) * Z), im)
    sheet.save(sys.argv[1]); print(sheet.size)
