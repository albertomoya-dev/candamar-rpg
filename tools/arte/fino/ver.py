"""Hoja de prueba con varias piezas de obra.py o aldea.py. Uso: python ver.py destino.png modulo:funcion[:argumento] ..."""
import importlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from pieza import finish


def make(name):
    m, f, *a = name.split(":")
    return finish(getattr(importlib.import_module(m), f)(*(eval(a[0] + ",") if a else ())))[0]


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(make, sys.argv[2:]))
    x = y = tall = 0; spots = []
    for g in got:
        h, w = g.shape[:2]
        if x + w > 1400 and x:
            x, y, tall = 0, y + tall + 12, 0
        spots.append((x, y)); x += w + 16; tall = max(tall, h)
    sheet = Image.new("RGB", (1420, y + tall), (98, 110, 66))
    for g, at in zip(got, spots):
        im = Image.fromarray(g, "RGBA"); sheet.paste(im, at, im)
    sheet.save(sys.argv[1]); print(sheet.size)
