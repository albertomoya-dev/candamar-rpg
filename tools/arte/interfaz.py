"""Marcos, iconos y efectos. Uso: python interfaz.py

La interfaz se guarda al doble de tamaño: así su píxel mide lo mismo que el del mundo.
"""
import math
import os
import numpy as np
from PIL import Image
from generar import APRON, Canvas, FIRE, INK, OUT, RED, RUNE, SKIN, STONE, WOOD, noise, ramp
from lugares import FLOUR, ROOT, root_line
import personajes as P

NIGHT = ramp("120e16 1b1620 262030 352c40")
BRASS = ramp("2a1f1c 5a4330 8f6c42 c9a05c")
CLOTH = ramp("1f1426 33203f 48305a 6a4a7c")  # el paño morado del luto


def save2(c, name):
    """Al doble, píxel a píxel."""
    folder = os.path.join(OUT, "interfaz")
    os.makedirs(folder, exist_ok=True)
    Image.fromarray(c.a, "RGBA").resize((c.w * 2, c.h * 2), Image.NEAREST).save(os.path.join(folder, name + ".png"))


def folds(x, y, h, grain):
    """Pliegues que caen a plomo: cresta clara, valle oscuro, y algo más anchos cuanto más abajo."""
    wave = math.sin((x + math.sin(x * 0.045) * 9) * math.tau / 15 + y * 0.012)
    return int(np.clip(1.55 + wave * 1.25 - y / h * 0.35 + (grain - 0.5) * 0.7, 0, 3))


def drape():
    """El paño que cubre el pie de la pantalla: dobladillo bordado y pliegues. Encima se clavan los papeles."""
    w, h = 640, 68
    c, n = Canvas(w, h), noise(w, h, 7, 11)
    for x in range(w):
        sag = round(1.5 + 1.5 * math.sin(x * math.tau / 80))  # cuelga de clavos
        for y in range(sag, h):
            t = folds(x, y, h, n[y, x])
            c.px(x, y, CLOTH[max(0, t - (1 if y > 9 else 0))])
        c.px(x, sag, INK); c.px(x, sag + 1, CLOTH[3]); c.px(x, sag + 2, BRASS[2 if x % 4 else 3]); c.px(x, sag + 3, CLOTH[0])
        c.px(x, sag + 6, BRASS[1 if x % 6 < 3 else 2]) if x % 6 not in (2, 5) else None
    for x in range(0, w, 80):
        c.rect(x + 59, 2, 3, 3, STONE[3]); c.px(x + 59, 2, STONE[4]); c.rect(x + 59, 5, 3, 1, INK)
    save2(c, "pano_barra")


PAPER = ramp("3b2c22 8c7454 b59c72 cdb68c")


def papers():
    """Seis papeles rotos, clavados con un clavo: cada habilidad es una nota distinta."""
    for k in range(6):
        w, h = 60, 59
        c, r = Canvas(w, h), np.random.default_rng(40 + k)
        n, fine = noise(w, h, 13, 20 + k), noise(w, h, 3, 30 + k)
        edge = [noise(80, 1, 6, 50 + k * 4 + s)[0] * 3.4 + noise(80, 1, 2, 90 + k * 4 + s)[0] * 1.6 for s in range(4)]
        torn = int(r.integers(0, 4))  # una esquina que falta
        for y in range(h):
            for x in range(w):
                inside = min(x - edge[0][y] + 1, w - 2 - x - edge[1][y] + 1, y - edge[2][x] + 1, h - 2 - y - edge[3][x] + 1)
                cx, cy = (x if torn % 2 == 0 else w - 1 - x), (y if torn > 1 else h - 1 - y)
                inside = min(inside, cx + cy - 5 - k % 3)
                if inside < 0:
                    continue
                t = 2.45 + (n[y, x] - 0.5) * 1.5 + (fine[y, x] - 0.5) * 0.5 - (0.9 if inside < 1.6 else 0) - y / h * 0.35
                t += 1.6 * min(1, max(0, (y - 17 + (n[y, x] - 0.5) * 16) / 8)) if inside >= 1.6 and y < 53 + fine[y, x] * 4 else 0  # limpio donde se escribe
                c.px(x, y, PAPER[int(np.clip(t, 1, 3))])
        stain = (r.integers(5, 12), r.integers(18, 24), r.integers(4, 7))
        for a in range(0, 360, 4):  # cerco de un vaso
            x, y = stain[0] + math.cos(math.radians(a)) * stain[2], stain[1] + math.sin(math.radians(a)) * stain[2]
            if y < 28 and c.filled(round(x), round(y)) and r.random() < 0.6:
                c.px(x, y, PAPER[1])
        c.outline()
        x = 30 + int(r.integers(-3, 4))
        c.rect(x - 1, 2, 4, 4, INK); c.rect(x - 1, 1, 3, 3, STONE[2]); c.rect(x - 1, 1, 2, 1, STONE[4]); c.px(x - 1, 2, STONE[3])
        save2(c, "papel_%d" % (k + 1))
        light = Canvas(w + 4, h + 4)  # el filo de luz de la elegida
        solid = np.zeros((h + 4, w + 4), bool); solid[2:-2, 2:-2] = c.a[:, :, 3] > 0
        for _ in range(2):
            solid = P.grow(solid)
        light.a[solid] = (*FIRE[2], 255)
        save2(light, "papel_%d_luz" % (k + 1))


def rim(c, name, color=None):
    """Un filo de luz de dos píxeles alrededor de la silueta."""
    light = Canvas(c.w + 4, c.h + 4)
    solid = np.zeros((c.h + 4, c.w + 4), bool); solid[2:-2, 2:-2] = c.a[:, :, 3] > 0
    for _ in range(2):
        solid = P.grow(solid)
    light.a[solid] = (*(color or FIRE[2]), 255)
    save2(light, name)


def standards():
    """Estandartes colgados: cada combatiente, en el hueco de un respaldo de trono."""
    blue, blood = ramp("141a26 1d2a3c 2a3d54 3f5a78"), ramp("1f0d13 341620 4d1e2a 6b2a35")
    for name, cloth_, metal in (("estandarte_aliado", blue, BRASS), ("estandarte_enemigo", blood, ramp("1a1a22 393945 5f606b 8f8f98"))):
        w, h = 54, 64
        c, n = Canvas(w, h), noise(w, h, 7, 17)
        low = lambda x: round(52 + (1 - abs(x - 26.5) / 23) * 8 + (n[5, x] - 0.5) * 2)
        for x in range(4, 50):
            for y in range(2, low(x)):
                c.px(x, y, cloth_[max(0, folds(x, y, h, n[y, x]) - (1 if y < 5 else 0))])
            c.px(x, low(x) - 2, metal[2 if x % 4 else 3]); c.px(x, low(x) - 1, cloth_[0])
        for y in range(5, 51):
            if y % 4 < 2:
                c.px(6, y, metal[1]); c.px(47, y, metal[1])
        c.outline()
        c.rect(0, 0, w, 4, INK); c.rect(1, 1, w - 2, 2, WOOD[2]); c.rect(1, 1, w - 2, 1, WOOD[4])  # la vara
        for x in (0, w - 4):
            c.rect(x, 0, 4, 5, INK); c.rect(x + 1, 1, 2, 3, metal[2]); c.px(x + 1, 1, metal[3])
        hole = lambda x, y: abs(x - 26.5) < 12 and y < 32 and (y >= 17 or math.hypot(x - 26.5, y - 17) < 12.2)
        for y in range(3, 36):  # el respaldo: arco, dos montantes con pomo y asiento
            for x in range(9, 45):
                d = math.hypot(x - 26.5, y - 17)
                if hole(x, y):
                    c.a[y, x] = 0
                elif (y < 17 and d < 15.4) or (17 <= y < 32 and abs(x - 26.5) < 15):
                    edge = d if y < 17 else abs(x - 26.5)
                    c.px(x, y, INK if edge > 14.2 or edge < 12.9 else metal[3 if (x < 26 and y < 26) else 2])
        for x in (11, 39):
            c.rect(x - 1, 8, 5, 27, INK); c.rect(x, 9, 3, 25, metal[2]); c.rect(x, 9, 1, 25, metal[3]); c.rect(x + 2, 9, 1, 25, metal[1])
            c.rect(x - 1, 4, 5, 5, INK); c.rect(x, 5, 3, 3, metal[2]); c.px(x, 5, metal[3]); c.rect(x - 1, 20, 5, 1, INK)
        c.rect(9, 32, 36, 4, INK); c.rect(10, 33, 34, 2, metal[2]); c.rect(10, 33, 34, 1, metal[3])
        c.rect(25, 1, 4, 4, INK); c.rect(26, 2, 2, 2, FIRE[2] if metal is BRASS else RED[2])
        save2(c, name)
    rim(c, "estandarte_luz")


def strips():
    """Botones: tiras de papel sujetas con dos clavos. Marco de nueve partes."""
    w, h = 64, 26
    n = noise(w, h, 5, 61)
    edge = [noise(80, 1, 5, 70 + s)[0] * 2.6 for s in range(4)]
    base = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            inside = min(x - edge[0][y], w - 1 - x - edge[1][y], y - edge[2][x] * 0.7, h - 1 - y - edge[3][x])
            if inside >= 0:
                t = 3.4 + (n[y, x] - 0.5) * 0.5 - max(0, 3.2 - inside) * 0.45 - (0.6 if y > h - 4 else 0)  # sucio solo por los bordes: en medio se escribe
                base.px(x, y, PAPER[int(np.clip(t, 1, 3))])
    base.outline()
    for name, tone, light in (("boton", 0.94, None), ("boton_encima", 1.0, FIRE[2]), ("boton_pulsado", 0.80, FIRE[1]), ("boton_apagado", 0.42, None)):
        c = Canvas(w, h)
        c.a[:] = base.a
        c.a[:, :, :3] = (c.a[:, :, :3] * tone).astype(np.uint8)
        if light:
            solid = c.a[:, :, 3] > 0
            c.a[solid & ~(np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1) & (YY(h, w) > 0))] = (*light, 255)
        for x in (4, w - 7):
            c.rect(x, 4, 3, 3, INK); c.rect(x, 3, 2, 2, STONE[2 if tone > 0.5 else 1]); c.px(x, 3, STONE[4 if tone > 0.5 else 2])
        save2(c, name)
    # El elegido con el teclado: solo el filo del papel, encendido. Se pinta encima del botón.
    solid, c = base.a[:, :, 3] > 0, Canvas(w, h)
    inner = np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1) & (YY(h, w) > 0)
    c.a[solid & ~inner] = (*FIRE[3], 255)
    save2(c, "boton_foco")


def YY(h, w):
    """Falso en el borde de la imagen, para que el filo también lo recorra."""
    y, x = np.mgrid[0:h, 0:w]
    return np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))


def hanging():
    """Paneles: paño oscuro con pespunte, clavado por arriba y raído por abajo. Marco de nueve partes."""
    w, h = 64, 48
    c, n = Canvas(w, h), noise(w, h, 8, 81)
    dark = ramp("15101b 1b1522 221a2a 33263f")
    fray = noise(80, 1, 3, 82)[0]
    for x in range(1, w - 1):
        for y in range(1, h - 1 - int(fray[x] * 2.4)):
            wave = math.sin(x * math.tau / 16)
            c.px(x, y, dark[int(np.clip(1.4 + wave * 0.7 + (n[y, x] - 0.5) * 0.8, 0, 2))])
    c.rect(1, 1, w - 2, 1, dark[3])
    for x in range(4, w - 4):
        if x % 4 < 2:
            c.px(x, 3, BRASS[2]); c.px(x, h - 6, BRASS[1])
    for y in range(4, h - 6):
        if y % 4 < 2:
            c.px(3, y, BRASS[1]); c.px(w - 4, y, BRASS[1])
    c.outline()
    for x in (4, w - 7):
        c.rect(x, 1, 3, 3, INK); c.rect(x, 0, 2, 2, STONE[3]); c.px(x, 0, STONE[4])
    save2(c, "panel")


def seal():
    """Sello de lacre con el trono vacío: termina el turno."""
    wax = ramp("3a0f18 6f1f2a 9c2f35 c9564a")
    c, n = Canvas(40, 40), noise(400, 1, 40, 8)[0]
    for y in range(40):
        for x in range(40):
            dx, dy = x - 19.5, y - 19.5
            a, r = math.atan2(dy, dx), math.hypot(dx, dy)
            rim = 16.6 + math.sin(a * 3 + 1) * 1.1 + math.sin(a * 7) * 0.7
            if r < rim:
                light = -(dx + dy) / 34
                t = 1.75 + light * 1.4 if r > 12.6 else 1.25 + light * 0.4
                t += 0.9 if 12.6 < r < 13.8 and light < -0.1 else -1.0 if 12.0 < r <= 12.8 and light > 0.1 else 0
                c.px(x, y, wax[int(np.clip(t, 0, 3))])
    for x, y, w, h in ((14, 11, 2, 18), (24, 11, 2, 18), (16, 12, 8, 1), (16, 21, 8, 2), (16, 23, 1, 1), (23, 23, 1, 1), (14, 9, 2, 2), (24, 9, 2, 2), (19, 9, 2, 3), (17, 10, 6, 1)):
        c.rect(x + 1, y + 1, w, h, wax[0]); c.rect(x, y, w, h, wax[3])
    c.outline(); save2(c, "lacre")


def cloth(name, w, h):
    """Tira de paño de luto, deshilachada por los lados: lleva los avisos."""
    c, r, n = Canvas(w, h), np.random.default_rng(5), noise(w, h, 9, 6)
    for y in range(h):
        left, right = 3 + int(r.integers(0, 5)), w - 4 - int(r.integers(0, 5))
        for x in range(left, right):
            c.px(x, y, CLOTH[folds(x, y, h, n[y, x])])
        if r.random() < 0.5:
            c.px(left - 2, y, CLOTH[1]); c.px(right + 1, y, CLOTH[1])
    c.rect(7, 2, w - 14, 1, CLOTH[3]); c.rect(7, h - 3, w - 14, 1, CLOTH[0])
    for x in range(8, w - 8, 4):
        c.px(x, 2, BRASS[2]); c.px(x, h - 3, BRASS[1])
    save2(c, name)


# --- Iconos de 24x24: salen de las mismas armas y brazos que llevan los personajes ---------------

def stage():
    return Canvas(P.SIZE, P.SIZE)


def crop(c, cx, cy, size=24):
    out = Canvas(size, size)
    solid = c.a[:, :, 3] > 0
    c.a[P.grow(solid) & ~solid] = (*INK, 255)
    out.a[:] = c.a[cy - size // 2:cy + size // 2, cx - size // 2:cx + size // 2]
    return out


def lines(c, points, color):
    for x, y, long in points:
        c.rect(x, y, long, 1, color)


def fist(c, x, y, colors=None):
    skin = colors or P.SKIN
    P.over(c, P.limb([(x - 15, y + 3), (x - 6, y + 1), (x + 1, y)], (8, 7, 6), P.BLUE), P.BLUE[0])
    P.over(c, P.limb([(x - 3, y), (x + 3, y)], (7, 6.6), P.LEATHER), P.LEATHER[0])
    P.over(c, P.limb([(x + 4, y - 1.5), (x + 6, y + 1.5)], (8.4, 8.4), skin), skin[0])
    for k in range(3):
        c.rect(x + 6 + (k == 1), y - 3 + k * 2, 3, 1, skin[1])


def icons():
    m = P.SIZE // 2
    out = Canvas(24, 24)  # tajo: la espada y la sangre que suelta
    for k in range(13):  # la hoja, de la guarda a la punta
        x, y = 6 + k, 17 - k
        wide = 3 if k < 11 else 2 if k == 11 else 1
        for j in range(-1, wide + 1):
            out.px(x + j, y, INK)
        out.px(x, y, STONE[4]); out.px(x + 1, y, P.IRON[3] if wide > 1 else INK)
        if wide > 2:
            out.px(x + 2, y, P.IRON[2])
    for k in range(-3, 4):  # guarda, cruzada a la hoja
        out.px(6 + k, 18 + k, BRASS[2]); out.px(7 + k, 18 + k, BRASS[1])
    for k in range(4):
        out.rect(4 - k, 19 + k, 2, 1, WOOD[2])
    out.rect(0, 22, 2, 2, BRASS[2])
    for x, y, t in ((20, 11, 1), (20, 12, 2), (17, 15, 1), (21, 16, 1), (21, 17, 2), (18, 19, 1), (14, 18, 1)):
        out.px(x, y, RED[t]); out.px(x, y + 1, RED[t])
    save2(out, "icono_tajo")
    for name, strong in (("empujon", False), ("embate", True)):
        c = stage(); fist(c, m - 2, m)
        out = crop(c, m, m)
        for y, long in ((4, 6), (8, 4), (17, 5), (20, 7)):
            out.rect(0, y, long, 1, APRON[1])
        if strong:
            for a in range(0, 360, 45):
                for k in range(3, 7):
                    out.px(18 + math.cos(math.radians(a)) * k, 12 + math.sin(math.radians(a)) * k, FIRE[2 if k < 5 else 1])
        save2(out, "icono_" + name)
    c = stage(); P.over(c, P.weapon((m - 7, m + 8), -48, "honda"), INK); out = crop(c, m, m)
    for a in range(-150, 60, 9):
        out.px(5 + math.cos(math.radians(a)) * 15, 20 + math.sin(math.radians(a)) * 15, APRON[0 if a < -60 else 1])
    save2(out, "icono_honda")
    out = Canvas(24, 24)  # la piedra, ya en el blanco
    for a in range(0, 360, 6):
        for rad, col in ((9, APRON[1]), (5, RED[1])):
            out.px(12 + math.cos(math.radians(a)) * rad, 12 + math.sin(math.radians(a)) * rad, col)
    for k in range(3):
        out.rect(12, k, 1, 2, APRON[2]); out.rect(12, 22 - k, 1, 2, APRON[2]); out.rect(k, 12, 2, 1, APRON[2]); out.rect(22 - k, 12, 2, 1, APRON[2])
    out.rect(10, 10, 5, 5, STONE[2]); out.rect(10, 10, 4, 2, STONE[4]); out.rect(11, 9, 3, 1, STONE[3]); out.rect(10, 14, 5, 1, STONE[1])
    for k in range(6):
        out.px(9 - k, 15 + k, APRON[0 if k % 2 else 1])
    save2(out, "icono_tiro_certero")
    c = stage(); P.over(c, P.weapon((m, m + 9), -90, "espada", rune=True), INK); out = crop(c, m, m)
    for x, y, t in ((4, 6, 2), (19, 4, 3), (6, 14, 1), (20, 12, 2), (3, 19, 1), (17, 18, 1), (9, 3, 1)):
        out.px(x, y, RUNE[t]); out.px(x, y - 1, RUNE[1]); out.px(x, y + 1, RUNE[1]); out.px(x - 1, y, RUNE[1]); out.px(x + 1, y, RUNE[1])
    save2(out, "icono_hoja_cargada")
    c = stage(); P.over(c, P.weapon((m - 13, m + 8), -38, "recta", rune=True), INK); P.slash(c, (m - 13, m + 13), 32, -80, 4, 8, True); save2(crop(c, m, m), "icono_hoja_runica")
    out = Canvas(24, 24)  # mesa volcada
    for k in range(13):
        out.rect(3 + k * 0.35, 6 + k, 16, 1, WOOD[3 if k % 4 else 1])
    out.rect(3, 5, 16, 1, WOOD[4]); out.rect(5, 1, 2, 5, WOOD[2]); out.rect(15, 1, 2, 5, WOOD[2]); out.rect(7, 19, 17, 1, INK)
    out.outline(); lines(out, ((19, 6, 3), (21, 10, 2), (0, 16, 3)), APRON[1]); save2(out, "icono_volcar_mesa")
    out = Canvas(24, 24)  # aliento: un corazón y el vaho que sale de él
    for y in range(24):
        for x in range(24):
            u, v = (x - 11.5) / 7.5, (13.5 - y) / 7.2
            if (u * u + v * v - 1) ** 3 - u * u * v ** 3 < 0:
                out.px(x, y, RED[2] if u + v * -1 < -0.4 or (u < -0.2 and v > 0.4) else RED[1] if u < 0.4 else RED[0])
    out.rect(7, 9, 3, 2, SKIN[3]); out.outline()
    for x, y in ((8, 4), (9, 3), (9, 2), (8, 1), (13, 4), (14, 3), (14, 2), (13, 1), (13, 0), (18, 5), (19, 4), (19, 3)):
        out.px(x, y, APRON[2])
    save2(out, "icono_aliento")


def small():
    """Señales pequeñas: energía, espera, heridas, y si queda moverse o actuar."""
    c = Canvas(9, 11)  # reloj de arena
    c.rect(1, 0, 7, 1, WOOD[2]); c.rect(1, 10, 7, 1, WOOD[1])
    for y in range(1, 10):
        half = abs(y - 5) * 0.62 + 0.5
        c.rect(4.5 - half, y, half * 2, 1, APRON[2] if y < 5 else APRON[1])
        if y in (3, 4) or y > 6:
            c.rect(4.5 - half * 0.7, y, max(1, half * 1.4), 1, FIRE[1])
    c.outline(); save2(c, "espera")
    for name, colors in (("energia", (RUNE[1], RUNE[3], RUNE[0])), ("energia_vacia", (NIGHT[2], NIGHT[3], NIGHT[1]))):
        c = Canvas(9, 11)
        for y in range(9):
            half = min(y, 8 - y) * 0.85 + 0.6
            c.rect(4.5 - half, y + 1, half * 2, 1, colors[0])
            c.rect(4.5 - half, y + 1, max(1, half * 0.7), 1, colors[1] if y < 6 else colors[0]); c.px(4.5 + half - 1, y + 1, colors[2])
        c.outline(); save2(c, name)
    c = Canvas(12, 12)  # brazo herido
    c.rect(1, 2, 4, 3, SKIN[2]); c.rect(3, 4, 4, 3, SKIN[2]); c.rect(6, 6, 4, 4, SKIN[2]); c.rect(1, 2, 4, 1, SKIN[3]); c.rect(4, 5, 4, 2, RED[2]); c.rect(4, 7, 3, 1, RED[1]); c.px(5, 9, RED[2]); c.outline(); save2(c, "herida_brazo")
    c = Canvas(12, 12)  # pierna herida
    c.rect(3, 1, 4, 5, SKIN[2]); c.rect(3, 1, 1, 5, SKIN[3]); c.rect(4, 5, 3, 4, SKIN[2]); c.rect(4, 9, 6, 2, WOOD[2]); c.rect(3, 5, 4, 2, RED[2]); c.rect(4, 7, 2, 1, RED[1]); c.outline(); save2(c, "herida_pierna")
    c = Canvas(12, 10)  # flecha que vuelve: deshacer
    for a in range(-90, 100, 6):
        x, y = 6 + math.cos(math.radians(a)) * 3.4, 5 + math.sin(math.radians(a)) * 2.9
        c.rect(x, y, 2, 1, INK)
    c.rect(2, 7, 5, 1, INK); c.rect(3, 2, 4, 1, INK)
    for k in range(3):
        c.rect(1 + k, 2 - k, 1, 1 + 2 * k, INK)
    save2(c, "deshacer")
    c = Canvas(14, 12)  # bota: moverse
    c.rect(4, 1, 4, 6, P.LEATHER[2]); c.rect(4, 1, 4, 1, P.LEATHER[3]); c.rect(4, 6, 8, 3, P.LEATHER[2]); c.rect(4, 6, 1, 3, P.LEATHER[3]); c.rect(3, 9, 10, 1, P.LEATHER[0]); c.rect(8, 6, 3, 1, P.LEATHER[3]); c.outline(); save2(c, "mover")
    c = Canvas(14, 12)  # espadas cruzadas: actuar
    for k in range(9):
        c.px(2 + k, 1 + k, STONE[4]); c.px(3 + k, 1 + k, STONE[2]); c.px(11 - k, 1 + k, STONE[4]); c.px(10 - k, 1 + k, STONE[2])
    c.rect(1, 8, 4, 1, BRASS[3]); c.rect(9, 8, 4, 1, BRASS[3]); c.outline(); save2(c, "actuar")


# --- Efectos: van dentro del mundo, a su tamaño ---------------------------------------------------

def effects():
    # raíces que revientan el suelo: cinco fotogramas de 44x48
    c = Canvas(44 * 5, 48)
    for f, grow_ in enumerate((0.25, 0.75, 1.0, 0.92, 0.45)):
        part = Canvas(44, 48)
        for n, (x, lean, tall, thick) in enumerate(((14, -9, 24, 5), (30, 10, 22, 5), (22, -3, 38, 7), (25, 7, 30, 5), (18, -14, 15, 4))):
            up = tall * grow_
            root_line(part, [(x, 44), (x + lean * 0.3, 44 - up * 0.5), (x + lean, 44 - up)], thick, 0.08 * (n % 3), 0.8, P.ROOT)
        for x in range(6, 39):  # tierra levantada
            bow = ((x - 22) / 17) ** 2  # montón redondeado, no una caja: el pie se curva hacia los lados
            high = max(0, (3.4 + 1.6 * math.sin(x * 0.9 + f)) * (1 - bow * 0.8))
            low = 46 - round(bow * 5) - (x * 7 + f) % 3 // 2
            if x % 11 == f:
                continue
            part.rect(x, low - high, 1, high + 1, ramp("3d302f 54423a 6e5846")[(x + f) % 3])
        part.outline()
        c.a[:, f * 44:(f + 1) * 44] = part.a
    c.save("brote", "efectos")
    # estrella de impacto: tres fotogramas de 24x24
    c = Canvas(72, 24)
    for f, (inner, outer) in enumerate(((1, 6), (2, 10), (7, 11))):
        for a in range(0, 360, 2):
            spike = abs(math.cos(math.radians(a * 2.5))) ** 5
            for k in np.arange(inner if f == 2 else 0, inner + (outer - inner) * spike, 0.5):
                c.px(f * 24 + 12 + math.cos(math.radians(a)) * k, 12 + math.sin(math.radians(a)) * k, FIRE[3] if k < outer * 0.55 else FIRE[2])
    c.save("impacto", "efectos")
    # media luna de runas, mirando a la derecha
    c = Canvas(24, 40)
    for y in range(40):
        for x in range(24):
            r1, r2 = math.hypot((x - 2) / 20, (y - 19.5) / 19), math.hypot((x + 6) / 21, (y - 19.5) / 18)
            if r1 < 1 and r2 > 1:
                depth = (1 - r1) / 0.36
                c.px(x, y, RUNE[3] if depth < 0.28 else RUNE[2] if depth < 0.5 else RUNE[1] if depth < 0.85 else RUNE[0])
    c.save("media_luna", "efectos")
    # flecha y piedra, mirando a la derecha
    c = Canvas(18, 5)
    c.rect(2, 2, 13, 1, WOOD[4]); c.rect(14, 1, 2, 3, STONE[4]); c.rect(16, 2, 2, 1, STONE[4]); c.rect(0, 1, 4, 1, APRON[2]); c.rect(0, 3, 4, 1, APRON[1])
    c.save("flecha", "efectos")
    c = Canvas(7, 6)
    c.rect(1, 1, 5, 4, STONE[3]); c.rect(1, 1, 4, 1, STONE[4]); c.rect(2, 0, 3, 1, STONE[4]); c.rect(1, 4, 5, 1, STONE[1]); c.outline(); c.save("piedra", "efectos")


if __name__ == "__main__":
    hanging(); strips(); standards()
    cloth("pano", 180, 22); cloth("pano_grande", 360, 44); drape(); papers(); seal()
    icons(); small(); effects()
