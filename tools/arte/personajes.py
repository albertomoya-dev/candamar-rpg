"""Personajes articulados: un cuerpo por medidas, una pose por fotograma, y encima cabeza, ropa y arma.

Uso: python personajes.py [nombre...]   (escribe en assets/img/gente una hoja y su índice por personaje)
El índice guarda, para cada gesto y cada vista (frente, espaldas, perfil derecho), los recortes de la hoja:
[x, y, ancho, alto, dx, dy], con dx, dy contados desde el punto donde pisa.

Ángulos en grados sobre la pantalla: 0 derecha, 90 abajo, 180 izquierda, -90 arriba.
"W" es el brazo del arma (el derecho del personaje) y "O" el otro. Las poses de espaldas son las de frente en espejo.
"""
import json
import math
import sys
import os
from multiprocessing import Pool
import numpy as np
from generar import Canvas, INK, STONE, WOOD, SKIN, HAIR, APRON, RED, EARTH, LEAF, FIRE, RUNE, OUT, noise, ramp

SIZE, CX, FLOOR = 160, 80, 116
WALK = 6
REACH = {"espada": 22, "recta": 18, "hacha": 13, "maza": 16, "punal": 9}  # largo de las armas con las que se ataca
YS, XS = np.mgrid[0:SIZE, 0:SIZE].astype(float)
TEAL = ramp("1b262e 2b3f49 41606a 67878a")
LEATHER = ramp("241a1c 443029 6b4b37 95714d")
CLOTH = ramp("26232b 3f3a44 5e5760 837b7c")
MOSS = ramp("222721 3a4233 565f45 7a8059")
IRON = ramp("23252f 454b58 737b86 b4bbbd")
ORC = ramp("2f3b30 4d6143 718752 9aab69")
WHITE = ramp("4d4a52 88858a b9b5b2 dedad0")
GINGER = ramp("4a2320 8a432b bd6a34 dc9a50")
GINGER_DARK = ramp("2e181b 57291f 813c25 a9562e")
TAN = ramp("4f2f33 82523f b07a56 d3a47c")
WINE = ramp("2a171c 4b2429 6b3535 8a4c42")
OCHRE = ramp("33291f 5d4b34 88724d ad9969")
FUR = ramp("1c171c 372c2c 58473f 806a55")
NIGHT = ramp("17141b 28232c 3d3540 5a4e58")
BLUE = ramp("1d2233 33415a 4f6685 8199ae")
STRAW = ramp("3a2a1e 6a4f2c 9a7a44 c4a566")
CRIMSON = ramp("3a1220 6e1f2a a5352f d2603f")
PLUM = ramp("1e1626 35253d 523a58 7a5a78")
ROOT = ramp("1c1519 47312a 7a573c ab8457")  # madera viva: más cálida y clara que la del decorado


def over(base, layer, sep=None):
    """Pone una pieza encima; sep dibuja su borde solo donde pisa otra pieza."""
    top, under = layer.a[:, :, 3] > 0, base.a[:, :, 3] > 0
    if sep is not None:
        base.a[grow(top) & ~top & under] = (*sep, 255)
    base.a[top] = layer.a[top]


def grow(mask):
    out = mask.copy()
    out[1:] |= mask[:-1]; out[:-1] |= mask[1:]; out[:, 1:] |= mask[:, :-1]; out[:, :-1] |= mask[:, 1:]
    return out


def paint(mask, value, colors):
    """Rellena la máscara con la rampa: value 0 es el tono más oscuro y 1 el más claro."""
    layer = Canvas(SIZE, SIZE)
    index = np.clip((value * len(colors)).astype(int), 0, len(colors) - 1)
    layer.a[mask, :3] = np.array(colors, np.uint8)[index][mask]
    layer.a[mask, 3] = 255
    return layer


def limb(points, widths, colors, dark=0.0):
    """Miembro de grosor variable: un ancho por punto, luz desde arriba a la izquierda."""
    best, ox, oy, full = np.full((SIZE, SIZE), 99.0), np.zeros((SIZE, SIZE)), np.zeros((SIZE, SIZE)), np.ones((SIZE, SIZE))
    for (a, b), (wa, wb) in zip(zip(points, points[1:]), zip(widths, widths[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((XS - a[0]) * dx + (YS - a[1]) * dy) / max(0.01, dx * dx + dy * dy), 0, 1)
        px_, py = XS - a[0] - t * dx, YS - a[1] - t * dy
        half = (wa + (wb - wa) * t) / 2
        d = np.hypot(px_, py) - half
        closer = d < best
        best, ox, oy, full = np.where(closer, d, best), np.where(closer, px_, ox), np.where(closer, py, oy), np.where(closer, half, full)
    return paint(best <= 0, 0.56 - (ox * 0.75 + oy * 0.45) / full * 0.42 - dark, colors[1:])


def widths_at(profile, t):
    ts = [p[0] for p in profile]
    return [float(np.interp(t, ts, [p[k] for p in profile])) for k in range(1, len(profile[0]))]


def polar(at, degrees, length):
    a = math.radians(degrees)
    return (at[0] + math.cos(a) * length, at[1] + math.sin(a) * length)


def knee(hip, foot, length, forward=1.0):
    """Rodilla de una pierna de esa longitud; forward dobla hacia delante (perfil) o hacia fuera (frente)."""
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    d = max(0.1, math.hypot(dx, dy))
    bend = math.sqrt(max(0, (length / 2) ** 2 - (d / 2) ** 2)) * forward
    return ((hip[0] + foot[0]) / 2 + dy / d * bend, (hip[1] + foot[1]) / 2 - dx / d * bend)


def boot(at, side, size, colors, dark=0.0):
    """Caña más estrecha que el pie, vuelta clara arriba y suela oscura."""
    x, y = at
    dx, up = XS - x, y - YS
    shaft, tall = size * 0.42, size * 0.55 + 2
    leg = (abs(dx) <= shaft) & (up >= 0) & (up <= tall)
    foot = (dx >= -shaft) & (dx <= size * 0.95) & (up >= 0) & (up <= size * 0.5 - np.maximum(0, dx - size * 0.45)) if side else \
        (abs(dx) <= size * 0.56) & (up >= 0) & (up <= size * 0.45) & (abs(dx) + up <= size * 0.95)
    value = 0.62 - dx / size * 0.5 - np.where(up < 1, 0.4, 0) + np.where(leg & (up > tall - 1), 0.3, 0) - dark
    return paint(leg | foot, value, colors[1:])


# --- Armas -----------------------------------------------------------------

def weapon(hand, degrees, kind, flip=1, rune=False, pull=0):
    """El arma en coordenadas propias: 'along' a lo largo del mango y 'across' hacia el filo."""
    a = math.radians(degrees)
    along = (XS - hand[0]) * math.cos(a) + (YS - hand[1]) * math.sin(a)
    across = (-(XS - hand[0]) * math.sin(a) + (YS - hand[1]) * math.cos(a)) * flip
    layer = Canvas(SIZE, SIZE)

    def put(mask, colors):
        value = colors if isinstance(colors, tuple) else None
        layer.a[mask] = (*value, 255)

    if kind == "arco":  # 'along' es hacia donde apunta; pull, cuánto se ha tensado la cuerda
        bend = 3.5 - (across / 11.5) ** 2 * (5 + pull * 0.25)
        string = -1.6 - pull * (1 - abs(across) / 11.5)
        put((abs(across) <= 11.5) & (abs(along - string) <= 0.45), APRON[1])
        put((abs(across) <= 12) & (abs(along - bend) <= 1.0), WOOD[3]); put((abs(across) <= 12) & (along - bend <= -0.2) & (along - bend >= -1.0), WOOD[1])
        put((abs(across) <= 2) & (abs(along - bend) <= 1.2), LEATHER[1])
        if pull:
            put((along >= -1.6 - pull) & (along <= 11) & (abs(across) <= 0.5), WOOD[4]); put((along > 9) & (along <= 12.5) & (abs(across) <= (12.5 - along) * 0.5), IRON[3])
            put((along >= -1.6 - pull) & (along <= 1.5 - pull) & (abs(across) <= 1.3), APRON[2])
    elif kind == "honda":
        put((along >= 0) & (along <= 11) & (abs(across + np.sin(along * 0.4) * 0.8) <= 0.55), LEATHER[3])
        put(np.hypot(along - 12, across) <= 2.2, STONE[3]); put(np.hypot(along - 12.6, across - 0.8) <= 1.4, STONE[2])
    elif kind == "espada":
        put((along >= -5) & (along < 2) & (abs(across) <= 0.8), WOOD[2]); put((along >= -6) & (along < -4) & (abs(across) <= 1.4), IRON[1])
        edge = 2.4 + np.clip(along - 8, 0, 9) * 0.09  # se ensancha hacia la punta, como una cuchilla
        notch = abs(along - 13) < 0.9
        blade = (along >= 2.5) & (across >= -1.5) & (across <= edge - np.where(notch, 1.0, 0)) & (along <= 23 + across * 0.9)
        put(blade, IRON[2]); put(blade & (across < -0.5), IRON[1]); put(blade & (across > edge - 1.2 - np.where(notch, 1.0, 0)), IRON[3])
        put(blade & (abs(across + 0.2) < 0.6) & (np.sin(along * 1.7) > 0.8), GINGER[1])  # óxido
        put((along >= 1.6) & (along <= 3.2) & (abs(across) <= 3.2), IRON[1])
    elif kind == "recta":
        put((along >= -4) & (along < 1.5) & (abs(across) <= 0.8), WOOD[2]); put((along >= -5.5) & (along < -3.6) & (abs(across) <= 1.2), IRON[2])
        blade = (along >= 2) & (abs(across) <= 1.3) & (along <= 20 - abs(across) * 1.6)
        put(blade, IRON[3]); put(blade & (across < -0.4), IRON[2]); put((along >= 1.2) & (along <= 2.8) & (abs(across) <= 3.4), IRON[1])
    elif kind == "punal":
        put((along >= -3) & (along < 1) & (abs(across) <= 0.8), WOOD[2]); put((along >= 0.6) & (along <= 1.8) & (abs(across) <= 2.2), IRON[1])
        blade = (along >= 1.8) & (abs(across) <= 1.2) & (along <= 11 - abs(across))
        put(blade, IRON[3]); put(blade & (across < -0.3), IRON[2])
    elif kind == "maza":
        put((along >= -6) & (along <= 10) & (abs(across) <= 1.0), WOOD[3]); put((along >= -6) & (along <= 10) & (abs(across) <= 1.0) & (across < -0.2), WOOD[1])
        club = (along >= 7) & (along <= 18) & (abs(across) <= 1.6 + (along - 7) * 0.2)
        put(club, WOOD[2]); put(club & (across > 0.8), WOOD[3]); put(club & (across < -1.2), WOOD[1])
        put((abs(along - 9.5) < 0.9) & (abs(across) <= 2.4) | (abs(along - 15.5) < 0.9) & (abs(across) <= 3.4), IRON[1])
        put((abs(along - 12.5) < 0.8) & (abs(across) > 2.2) & (abs(across) < 4.8) | (along > 17.5) & (along < 20.5) & (abs(across) < 0.8), IRON[3])
    elif kind == "hacha":
        put((along >= -8) & (along <= 13) & (abs(across) <= 0.75), WOOD[3]); put((along >= -8) & (along <= 13) & (abs(across) <= 0.75) & (np.round(along) % 4 == 0), WOOD[1])
        reach = 1.7 + np.clip(across, 0, 9) * 0.62
        blade = (across > 0.4) & (across <= 6.6) & (along - 9.5 <= reach) & (along - 9.5 >= -reach * 1.25)
        put(blade, IRON[2]); put(blade & (across < 2.4), IRON[1]); put(blade & (across > 5.0), IRON[3])
        put((across <= -0.4) & (across >= -2.6) & (abs(along - 9.5) <= 1.5), IRON[1])
    elif kind == "baston":
        shaft = (along >= -5) & (along <= 25) & (YS <= FLOOR + 4) & (abs(across) <= 0.6)
        put(shaft, WOOD[3]); put(shaft & (np.round(along) % 5 == 0), WOOD[1])
        put((along >= -6) & (along <= -4) & (across <= 0.6) & (across >= -2.6), WOOD[4])
    if rune:  # el hechizo corre por el metal
        for tone in range(4):
            hit = (layer.a[:, :, :3] == IRON[tone]).all(axis=2) & (layer.a[:, :, 3] > 0) & (along > 3)
            layer.a[hit, :3] = RUNE[max(1, tone)]
    return layer


def slash(c, at, radius, a0, a1, thick, rune=False):
    """Estela del golpe: sin contorno, fina al nacer y ancha donde va el filo."""
    r = np.hypot(XS - at[0], YS - at[1])
    ang = np.degrees(np.arctan2(YS - at[1], XS - at[0]))
    span = a1 - a0
    f = ((ang - a0) * np.sign(span)) % 360 / abs(span)
    mask = (f <= 1) & (r <= radius) & (r >= radius - thick * f ** 0.8)
    edge = r > radius - 1.3 * f - 0.2
    tones = ((*RUNE[0], 255), (*RUNE[1], 255), (*RUNE[3], 255)) if rune else ((150, 158, 172, 150), (196, 196, 190, 205), (244, 236, 212, 255))
    for part, color in zip((mask, mask & (f > 0.45), mask & edge & (f > 0.2)), tones):
        c.a[part] = color


# --- Poses -----------------------------------------------------------------

# Cada gesto: [de frente, de perfil, y de espaldas si no vale el espejo de la de frente]
KEYS = {
    "empujar": [
        [dict(crouch=1, W=(140, -40), O=(40, -140), weapon=-110), dict(crouch=4, W=(104, 62), O=(76, 118), weapon=170, head=(0, 3)),
         dict(crouch=5, W=(100, 66), O=(80, 114), weapon=172, head=(0, 3)), dict(crouch=2, W=(110, 40), O=(70, 130), weapon=150, head=(0, 1))],
        [dict(lean=-4, crouch=2, shift=-2, W=(140, -10), O=(130, -20), weapon=-80, feet=[(-7, 0), (3, 0)]), dict(lean=8, crouch=4, shift=4, W=(14, -8), O=(6, -2), weapon=-82, feet=[(-10, 0), (9, 0)], head=(1, 2)),
         dict(lean=9, crouch=5, shift=5, W=(10, -4), O=(4, 0), weapon=-78, feet=[(-10, 0), (10, 0)], head=(1, 2)), dict(lean=3, crouch=2, shift=1, W=(70, 10), O=(60, 14), weapon=-30, feet=[(-6, 0), (5, 0)])],
        [dict(crouch=2, W=(140, 60), O=(40, 120), weapon=120), dict(crouch=1, W=(246, -84), O=(-66, -96), weapon=-140, head=(0, -1)),
         dict(crouch=1, W=(248, -86), O=(-68, -94), weapon=-140, head=(0, -1)), dict(crouch=1, W=(170, -60), O=(10, -120), weapon=-120)]],
    "volcar": [
        [dict(crouch=5, W=(104, 86), O=(76, 94), weapon=160, head=(0, 3)), dict(crouch=5, W=(112, 78), O=(68, 102), weapon=165, head=(0, 3)),
         dict(crouch=2, W=(150, 10), O=(30, 170), weapon=-150, head=(0, 1)), dict(crouch=1, W=(120, 60), O=(60, 120), weapon=140)],
        [dict(lean=5, crouch=6, shift=1, W=(62, 40), O=(56, 36), weapon=150, feet=[(-7, 0), (5, 0)], head=(1, 2)), dict(lean=6, crouch=5, shift=2, W=(40, 10), O=(36, 6), weapon=150, feet=[(-8, 0), (6, 0)], head=(1, 2)),
         dict(lean=5, crouch=1, shift=3, W=(-20, -50), O=(-14, -46), weapon=-120, feet=[(-9, 0), (6, 0)]), dict(lean=2, W=(60, 0), O=(50, 6), weapon=-40, feet=[(-5, 0), (4, 0)])],
        [dict(crouch=4, W=(150, 80), O=(30, 100), weapon=160, head=(0, 2)), dict(crouch=3, W=(200, -100), O=(-20, -80), weapon=-160),
         dict(W=(240, -90), O=(-60, -90), weapon=-150, head=(0, -1)), dict(W=(150, 90), O=(30, 90), weapon=140)]],
    "lanzar": [
        [dict(shift=1, W=(236, -96), O=(50, 100), weapon=190), dict(shift=1, W=(240, -92), O=(46, 96), weapon=-60), dict(shift=2, crouch=1, W=(232, -100), O=(40, 60), weapon=165, head=(1, 0)),
         dict(shift=-1, crouch=4, W=(104, 78), O=(40, 20), weapon=82, head=(0, 2)), dict(crouch=2, W=(108, 70), O=(56, 70), weapon=112, head=(0, 1))],
        [dict(lean=-1, W=(-104, -96), O=(70, 30), weapon=-175, feet=[(-4, 0), (4, 0)]), dict(lean=-2, W=(-98, -90), O=(60, 20), weapon=-20, feet=[(-5, 0), (4, 0)]),
         dict(lean=-5, crouch=2, shift=-1, W=(-130, -105), O=(24, 0), weapon=175, feet=[(-7, 0), (4, -2)]), dict(lean=7, crouch=3, shift=3, W=(-14, 4), O=(140, 110), weapon=6, feet=[(-9, 0), (9, 0)], head=(1, 1)),
         dict(lean=4, crouch=2, shift=1, W=(52, 40), O=(110, 80), weapon=74, feet=[(-6, 0), (6, 0)])],
        [dict(shift=1, W=(236, -96), O=(50, 100), weapon=190), dict(shift=1, W=(240, -92), O=(46, 96), weapon=-60), dict(shift=2, crouch=2, W=(170, 150), O=(40, 60), weapon=120),
         dict(shift=1, crouch=1, W=(248, -88), O=(50, 95), weapon=-90, head=(0, -1)), dict(crouch=1, W=(200, -100), O=(56, 90), weapon=-60)]],
    "cargar": [
        [dict(crouch=1, W=(128, -30), O=(56, 160), weapon=-92), dict(crouch=2, W=(124, -44), O=(52, -150), weapon=-90, head=(0, 1)),
         dict(crouch=3, W=(124, -48), O=(50, -146), weapon=-90, head=(0, 1)), dict(crouch=4, W=(126, -46), O=(50, -148), weapon=-88, head=(0, 2))],
        [dict(lean=0, crouch=1, W=(70, -50), O=(60, -40), weapon=-90, feet=[(-5, 0), (4, 0)]), dict(lean=-1, crouch=2, W=(56, -66), O=(46, -62), weapon=-92, feet=[(-6, 0), (5, 0)]),
         dict(lean=-2, crouch=3, W=(54, -70), O=(44, -64), weapon=-94, feet=[(-7, 0), (6, 0)]), dict(lean=-3, crouch=4, W=(60, -72), O=(48, -66), weapon=-98, feet=[(-8, 0), (6, 0)], head=(0, 1))]],
    "aliento": [
        [dict(crouch=5, W=(112, 88), O=(70, -140), weapon=94, head=(0, 4)), dict(crouch=4, W=(112, 88), O=(66, -146), weapon=94, head=(0, 1)), dict(crouch=3, W=(112, 88), O=(62, -150), weapon=94, head=(0, -1))],
        [dict(lean=5, crouch=6, W=(66, 70), O=(80, -60), weapon=92, feet=[(-7, 0), (5, 0)], head=(1, 4)), dict(lean=3, crouch=5, W=(62, 66), O=(76, -64), weapon=92, feet=[(-7, 0), (5, 0)], head=(1, 1)),
         dict(lean=0, crouch=4, W=(60, 62), O=(72, -68), weapon=92, feet=[(-7, 0), (5, 0)], head=(-1, -1))]],
    "esquivar": [
        [dict(lean=5, shift=4, crouch=3, W=(170, -100), O=(20, -30), weapon=-150, head=(1, 1), feet=[(-6, 0), (6, 0)]), dict(lean=2, shift=2, crouch=2, W=(130, 40), O=(40, 110), weapon=120)],
        [dict(lean=-9, shift=-4, crouch=3, W=(40, -80), O=(20, -70), weapon=-120, feet=[(-9, 0), (2, 0)], head=(-1, 1)), dict(lean=-3, shift=-2, crouch=2, W=(80, 0), O=(60, 0), weapon=-40, feet=[(-7, 0), (2, 0)])]],
    "fuerte": [
        [dict(shift=2, crouch=1, W=(214, -84), O=(-40, -130), weapon=-60), dict(shift=2, crouch=2, W=(236, -70), O=(-60, -120), weapon=-30, head=(1, 0)), dict(shift=-1, crouch=6, W=(104, 70), O=(78, 112), weapon=84, head=(0, 3)),
         dict(crouch=6, W=(102, 74), O=(80, 108), weapon=88, head=(0, 4)), dict(crouch=3, W=(106, 80), O=(64, 90), weapon=110, head=(0, 1))],
        [dict(lean=-4, crouch=2, shift=-1, W=(-160, -105), O=(-120, -100), weapon=-150, feet=[(-7, 0), (4, 0)]), dict(lean=-8, crouch=2, shift=-3, W=(-112, -100), O=(-98, -96), weapon=-168, feet=[(-8, 0), (4, -3)], head=(0, 0)),
         dict(lean=9, crouch=6, shift=4, W=(14, 24), O=(18, 28), weapon=34, feet=[(-10, 0), (10, 0)], head=(1, 2)), dict(lean=10, crouch=7, shift=4, W=(40, 44), O=(44, 46), weapon=58, feet=[(-10, 0), (10, 0)], head=(1, 3)),
         dict(lean=5, crouch=3, shift=1, W=(80, 50), O=(80, 40), weapon=30, feet=[(-7, 0), (6, 0)])],
        [dict(shift=2, crouch=1, W=(150, 40), O=(40, 60), weapon=60), dict(shift=2, crouch=3, W=(140, 60), O=(50, 90), weapon=80), dict(shift=1, crouch=1, W=(246, -92), O=(-62, -100), weapon=-92, head=(0, -1)),
         dict(crouch=2, W=(250, -88), O=(-60, -96), weapon=-86, head=(0, -1)), dict(crouch=2, W=(190, -90), O=(20, 90), weapon=-70)]],
}
# "bow" es el ángulo del arco, que va en la otra mano; "pull", cuánto se ha tensado
ARCHER_KEYS = [
    [dict(crouch=1, W=(110, 20), O=(62, 118), bow=118, pull=2), dict(crouch=1, W=(150, -10), O=(76, 92), bow=94, pull=6), dict(crouch=2, W=(165, -30), O=(80, 90), bow=90, pull=12, head=(-1, 1)),
     dict(crouch=2, W=(190, -60), O=(80, 90), bow=90, pull=0, head=(-1, 1)), dict(W=(120, 60), O=(66, 110), bow=112, pull=0)],
    [dict(lean=1, W=(74, 10), O=(56, 14), bow=38, pull=2, feet=[(-5, 0), (4, 0)]), dict(lean=-1, crouch=1, W=(150, -20), O=(6, 0), bow=0, pull=7, feet=[(-7, 0), (5, 0)]), dict(lean=-3, crouch=2, W=(176, -12), O=(0, 0), bow=0, pull=13, feet=[(-8, 0), (6, 0)]),
     dict(lean=-3, crouch=2, W=(196, -160), O=(0, 0), bow=-4, pull=0, feet=[(-8, 0), (6, 0)]), dict(lean=0, W=(100, 50), O=(48, 30), bow=44, pull=0, feet=[(-5, 0), (4, 0)])],
    [dict(crouch=1, W=(120, 40), O=(20, -60), bow=-60, pull=2), dict(crouch=1, W=(140, 60), O=(-60, -90), bow=-90, pull=6), dict(crouch=2, W=(130, 80), O=(-74, -90), bow=-90, pull=12),
     dict(crouch=2, W=(160, 120), O=(-74, -90), bow=-90, pull=0), dict(W=(110, 70), O=(40, 60), bow=-40, pull=0)],
]

def base_pose(spec, view):
    rest = spec["rest"][1 if view == 2 else 0]
    return {"lean": rest.get("lean", 0), "crouch": 0, "shift": rest.get("shift", 0), "head": rest.get("head", (0, 0)), "tilt": rest.get("tilt", 0),
            "feet": list(rest["feet"]), "W": rest["W"], "O": rest["O"], "weapon": rest.get("weapon", 90), "bow": rest.get("bow", 100), "armed": bool(spec.get("weapon")) and spec.get("offhand") is None}


def pose(spec, view, anim, i):
    p, side = base_pose(spec, view), view == 2
    leg, stride = spec["leg"], spec["stride"]
    if anim == "quieto" and i == 1:
        p["breath"] = 1
    elif anim == "andar":
        phase = math.tau * i / WALK
        swing = math.cos(phase)
        p["bob"], p["phase"] = round(abs(math.sin(phase))), phase
        loose_w, loose_o = spec.get("loose", (1.0, 1.0))
        if side:
            p["feet"] = [(stride * math.cos(phase + math.pi), -3.2 * max(0, math.sin(phase))), (stride * math.cos(phase), -3.2 * max(0, -math.sin(phase)))]
            p["lean"] += 1
            p["W"] = tuple(a + swing * k * loose_w for a, k in zip(p["W"], (34, 40)))
            p["O"] = tuple(a - swing * k * loose_o for a, k in zip(p["O"], (34, 40)))
        else:
            step = -1 if view == 1 else 1
            stance = [f[0] * 0.8 for f in p["feet"]]
            p["feet"] = [(stance[k], step * 1.5 * math.cos(q) - 3.0 * max(0, -math.sin(q))) for k, q in enumerate((phase + math.pi, phase))]
            p["shift"] = round(math.sin(phase) * 0.9)
            p["W"] = (p["W"][0] + 8 * swing * loose_w, p["W"][1] - 34 * max(0, swing) * loose_w, 1 - 0.16 * max(0, -swing) * loose_w)
            p["O"] = (p["O"][0] + 8 * swing * loose_o, p["O"][1] + 34 * max(0, -swing) * loose_o, 1 - 0.16 * max(0, swing) * loose_o)
    elif anim in ("empujar", "volcar", "lanzar", "cargar", "aliento", "esquivar", "fuerte"):
        keys = ARCHER_KEYS if anim == "lanzar" and spec.get("offhand") == "arco" else KEYS[anim]
        p.update(keys[1 if side else 2 if view == 1 and len(keys) > 2 else 0][i])
        k = min(1, leg / 13)
        p["feet"], p["crouch"], p["lean"] = [(a * k, b) for a, b in p["feet"]], round(p["crouch"] * k), round(p["lean"] * (0.4 + 0.6 * k))
        if anim == "lanzar" and "offhand" not in spec:
            p["held"] = "honda"
    elif anim in ("atacar", "hoja") and side:
        keys = [dict(lean=-2, crouch=1, shift=-1, W=(150, -115), O=(62, 25), weapon=-135, feet=[(-6, 0), (3, 0)]),
                dict(lean=-6, crouch=2, shift=-2, W=(-130, -100), O=(18, -12), weapon=-190, feet=[(-7, 0), (3, -2)], head=(1, 0)),
                dict(lean=7, crouch=4, shift=3, W=(2, 4), O=(152, 118), weapon=2, feet=[(-9, 0), (10, 0)], head=(1, 1)),
                dict(lean=9, crouch=5, shift=3, W=(58, 48), O=(140, 105), weapon=52, feet=[(-9, 0), (10, 0)], head=(1, 2)),
                dict(lean=4, crouch=2, shift=1, W=(88, 45), O=(105, 70), weapon=20, feet=[(-6, 0), (6, 0)])]
        p.update(keys[i])
        k = min(1, leg / 14)
        p["feet"], p["crouch"], p["lean"] = [(a * k, b) for a, b in p["feet"]], round(p["crouch"] * k), round(p["lean"] * (0.4 + 0.6 * k))
    elif anim in ("atacar", "hoja"):
        keys = [dict(shift=1, W=(195, -95), O=(62, 95), weapon=-72),
                dict(shift=2, crouch=1, lean=2, W=(228, -72), O=(48, 70), weapon=-28, head=(1, 0)),
                dict(shift=-1, crouch=4, lean=-2, W=(105, 66), O=(38, 20), weapon=80, head=(0, 2)),
                dict(shift=0, crouch=4, lean=1, W=(72, 48), O=(46, 40), weapon=55, head=(1, 3)),
                dict(crouch=2, W=(100, 80), O=(58, 80), weapon=100, head=(0, 1))]
        if view == 1:  # de espaldas golpea hacia el fondo
            keys[2] = dict(shift=1, crouch=2, W=(240, -100), O=(60, 100), weapon=-96, head=(0, -1))
            keys[3] = dict(shift=1, crouch=2, W=(262, -70), O=(58, 95), weapon=-60)
        p.update(keys[i])
    elif anim == "herido" and side:
        p.update([dict(lean=-6, shift=-2, W=(48, 5), O=(28, -30), weapon=-20, feet=[(-6, 0), (4, -1)], head=(-2, 0)),
                  dict(lean=2, crouch=4, shift=-2, W=(70, 150), O=(60, 155), weapon=70, feet=[(-6, 0), (3, 0)], head=(1, 3))][i])
    elif anim == "herido":
        p.update([dict(lean=3, shift=2, W=(152, 118), O=(20, -20), weapon=140, head=(2, -1)),
                  dict(crouch=4, W=(112, 100), O=(58, 160), weapon=115, head=(-1, 3))][i])
    elif anim == "caer":
        p.update([dict(lean=-9, crouch=2, shift=-3, W=(30, -50), O=(-20, -70), weapon=-70, feet=[(-5, 0), (5, -2)], head=(-3, 0)),
                  dict(lean=5, crouch=leg - 4, W=(88, 84), O=(80, 70), feet=[(-8, 0), (-3, 0)], head=(2, 4), armed=False),
                  dict(lean=13, crouch=leg - 2, shift=2, W=(60, 24), O=(48, 14), feet=[(-10, 0), (-6, 0)], head=(5, 8), armed=False)][i] if side else
                 [dict(lean=4, shift=2, W=(172, 128), O=(8, -40), weapon=150, head=(2, -2)),
                  dict(crouch=leg - 4, W=(100, 86), O=(80, 94), head=(1, 4), armed=False),
                  dict(lean=8, crouch=leg - 2, shift=2, W=(122, 96), O=(48, 70), head=(5, 8), armed=False)][i])
    elif anim == "muerto":
        p.update([dict(lean=-2, W=(-118, -84), O=(62, 118), feet=[(-1, 0), (6, -2)], head=(-1, 0), armed=False),
                  dict(lean=2, W=(-62, -100), O=(118, 80), feet=[(-3, 0), (1, 0)], head=(1, 1), armed=False)][i])
    return p


# --- Dibujo ----------------------------------------------------------------

def draw(spec, view, anim="quieto", i=0, blink=False):
    p = pose(spec, view, anim, i)
    side, back = view == 2, view == 1
    arms = spec.get("heavy", spec.get("weapon")) if anim == "fuerte" else spec.get("weapon")
    slung = "heavy" in spec and anim != "muerto" and not (anim == "fuerte" and i > 0)  # el arma grande, a la espalda
    if "heavy" in spec and anim == "fuerte" and i == 0:
        p["armed"] = False  # la mano va a buscarla
    rune = anim == "hoja" and i in (0, 1, 2, 3) or anim == "cargar" and i > 0
    p["armed_o"] = anim not in ("caer", "muerto")
    mirror = -1 if back else 1
    c = Canvas(SIZE, SIZE)
    bob, breath, phase = p.get("bob", 0), p.get("breath", 0), p.get("phase")
    hip_y = FLOOR - spec["leg"] - bob + p["crouch"]
    top = hip_y - spec["torso"] + breath
    hip_x = CX + p["shift"] * mirror
    lean = p["lean"] * (1 if side else mirror)

    def mid(y):  # eje del cuerpo a esa altura
        return hip_x + lean * min(1.0, max(0.0, (hip_y - y) / spec["torso"]))

    def sling():
        s = 1 if back else -1
        at_ = (mid(top + 9) + (5 if side else -5 * s), top + 12) if not side else (mid(top + 9) - 1, top + 13)
        over(c, weapon(at_, -118 if side else -90 + 34 * -s, spec["heavy"], 1), INK)

    if slung and not back:
        sling()
    # piernas: 0 la izquierda de la pantalla (o la lejana), 1 la otra
    feet = p["feet"] if not back else [(-p["feet"][1][0], p["feet"][1][1]), (-p["feet"][0][0], p["feet"][0][1])]
    for k in sorted((0, 1), key=lambda n: feet[n][1] if not side else n):
        s, far = (-1, 1)[k], side and k == 0
        hip = (hip_x + s * (0.8 if side else spec["hip"]), hip_y)
        foot = (CX + feet[k][0], FLOOR - 1 + feet[k][1])
        ankle = (foot[0], foot[1] - spec["boot"] * 0.7)
        joint = knee(hip, ankle, spec["leg"] + 0.4, 1.0 if side else -0.55 * s)
        over(c, limb([hip, joint, ankle], spec["leg_w"], spec["legs"], 0.3 if far else 0), spec["legs"][0])
        over(c, boot(foot, side, spec["boot"], spec["boots"], 0.3 if far else 0), spec["boots"][0])

    def arm(which):
        armed = which == "W" and p["armed"]
        near = which == "W"
        far = 0.28 if side and not near else 0.0
        angles = p[which]
        up, fore, reach = angles[0], angles[1], spec["arm"] * (angles[2] if len(angles) > 2 else 1)
        if side:
            start = (mid(top + 3) + (-0.5 if near else 2.0), top + 3.5)
        else:
            s = -1 if which == "W" else 1
            start = (mid(top + 3) + s * mirror * spec["shoulder"], top + 3 + s * p["tilt"])
            if back:
                up, fore = 180 - up, 180 - fore
        elbow = polar(start, up, reach * 0.5)
        hand = polar(elbow, fore, reach * 0.5)
        w0, w1, w2 = spec["arm_w"]
        over(c, limb([start, elbow, hand], (w0, w1, w2), spec["skin"], far), spec["skin"][0])
        cut = spec["sleeve"]
        if cut:
            end = polar(elbow, fore, reach * 0.5 * (cut * 2 - 1)) if cut > 0.5 else polar(start, up, reach * cut)
            pts, ws = ([start, elbow, end], (w0 + 0.5, w1 + 0.6, w2 + 0.9)) if cut > 0.5 else ([start, end], (w0 + 0.6, w1 + 1.0))
            over(c, limb(pts, ws, spec["sleeves"], far), spec["sleeves"][0])
        if spec.get("bracer"):
            over(c, limb([polar(elbow, fore, reach * 0.24), polar(elbow, fore, reach * 0.42)], (w2 + 1.0, w2 + 0.8), spec["bracer"], far), spec["bracer"][0])
        if armed:
            angle = p["weapon"] if not back else 180 - p["weapon"]
            over(c, weapon(hand, angle, p.get("held", arms), 1 if side else spec.get("edge", 1) * (-1 if back else 1), rune), INK)
        elif which == "O" and spec.get("offhand") and p["armed_o"]:
            over(c, weapon(hand, p["bow"] if not back else 180 - p["bow"], spec["offhand"], pull=p.get("pull", 0)), INK)
        r = spec["fist"] / 2
        fist = (abs(XS - hand[0]) <= r) & (abs(YS - hand[1]) <= r) & (abs(XS - hand[0]) + abs(YS - hand[1]) <= r * 1.55)
        over(c, paint(fist, 0.6 - ((XS - hand[0]) + (YS - hand[1])) / spec["fist"] * 0.5 - far, spec["skin"][1:]), spec["skin"][0])
        if spec.get("cushion") and near:  # acerico en la muñeca
            at = polar(elbow, fore, reach * 0.33)
            over(c, paint((abs(XS - at[0]) <= 1.6) & (abs(YS - at[1]) <= 1.1), 0.7 - (XS - at[0]) * 0.25, RED))
        if spec.get("pauldron") and near:
            tilt = 0 if side else (0.28 if back else -0.28)
            px_, py = XS - start[0] + side * 0.6, YS - start[1] + 0.5
            py = py - px_ * tilt
            rx = 4.6 if side else 5.4
            plate = (np.hypot(px_ / rx, py / 4.6) <= 1) & (py <= 2.4)
            rim = (py > 1.0) | (abs(py + 1.2) < 0.55)
            over(c, paint(plate, 0.66 - px_ * 0.07 - py * 0.07 - np.where(rim, 0.28, 0), IRON), INK)
        return hand

    order = ("O", "W")
    behind = back and anim in ("atacar", "hoja", "empujar", "fuerte", "lanzar", "volcar") and i in ((2, 3) if anim in ("atacar", "hoja", "fuerte", "lanzar", "volcar") else (1, 2))
    hidden = spec.get("hide_back", ()) if back and anim in ("quieto", "andar") else (("W", "O") if anim in ("empujar", "volcar", "fuerte") or "offhand" in spec else ("W",)) if behind else ()
    for which in ("O",) if side else hidden:
        arm(which)
    # tronco
    profile = spec["side"] if side else spec["front"]
    left, right = np.full(SIZE, 99.0), np.full(SIZE, -99.0)
    for y in range(top, hip_y + 2):
        w = widths_at(profile, (y - top) / max(1, hip_y + 1 - top))
        left[y], right[y] = mid(y) - w[0], mid(y) + (w[1] if side else w[0])
    shape = (XS >= np.round(left)[:, None]) & (XS <= np.round(right)[:, None])
    u = (XS - left[:, None]) / np.maximum(1, (right - left))[:, None]
    down = (YS - top) / spec["torso"]
    value = 0.86 - u * 0.62 - np.maximum(0, down - 0.45) * 0.28
    if spec.get("mail"):
        value = value + np.where((XS + YS) % 2 == 0, 0.13, -0.13)
    over(c, paint(shape, value, spec["torso_colors"][1:]), spec["torso_colors"][0])
    # falda o faldones
    skirt, rows = spec.get("skirt"), {}
    if skirt:
        start_y = hip_y - 3
        hem = max(start_y + 2, FLOOR - skirt["hem"] - (bob if skirt["hem"] > 5 else 0))
        l, r = np.full(SIZE, 99.0), np.full(SIZE, -99.0)
        for y in range(start_y, hem + 1):
            t = (y - start_y) / max(1, hem - start_y)
            half = skirt["top"] * (0.8 if side else 1) + skirt["flare"] * t ** 0.8
            sway = math.sin(phase * (2 if side else 1)) * t * 1.1 if phase is not None else 0
            trail = abs(math.cos(phase)) * t * 1.8 if phase is not None and side else 0
            x = mid(y)
            l[y], r[y] = x - half + sway - trail, x + half + sway + trail * 0.6
            rows[y] = (round(l[y]), round(r[y]))
        cloth = (XS >= np.round(l)[:, None]) & (XS <= np.round(r)[:, None])
        if skirt.get("ragged"):
            cloth &= ~((YS > hem - 2) & (np.sin(XS * 1.9) > 0.1 + (hem - YS) * 0.5))
        u = (XS - l[:, None]) / np.maximum(1, r - l)[:, None]
        value = 0.86 - u * 0.62 + 0.17 * np.cos(u * 11 + (phase or 0) * 0.5) - np.where(YS == hem, 0.25, 0)
        over(c, paint(cloth, value, skirt["colors"][1:]), skirt["colors"][0])
    spec["detail"](c, view, mid, top, hip_y, rows)
    if not side:
        for which in order:
            if which not in hidden:
                arm(which)
    if "mantle" in spec:
        spec["mantle"](c, view, mid, top)
    if slung and back:
        sling()
    # cabeza
    layer, hx, hy = head(spec, view, blink or anim in ("muerto",) or (anim == "herido" and i == 0), mid(top), top, p)
    over(c, layer, INK if not side else None)
    if "collar" in spec:
        spec["collar"](c, view, round(mid(top)), top)
    if side:
        arm("W")
    if anim == "muerto":  # tendido: boca arriba con la cabeza a la izquierda, o boca abajo al revés
        c.a = np.rot90(c.a, -1 if i else 1).copy()
        ys = np.where(c.a[:, :, 3].any(axis=1))[0]
        xs = np.where(c.a[:, :, 3].any(axis=0))[0]
        c.a = np.roll(c.a, (FLOOR + 1 - ys.max(), CX - (xs.min() + xs.max()) // 2), axis=(0, 1))
        if spec.get("weapon"):  # el arma, caída a su lado
            over(c, weapon((CX + (-14 if i else 6), FLOOR + 3), (-6 if i else 9) + (90 if spec["weapon"] == "arco" else 0), spec["weapon"], 1), INK)
    solid = c.a[:, :, 3] > 0
    c.a[grow(solid) & ~solid] = (*INK, 255)
    if anim in ("atacar", "hoja", "fuerte") and i == 2 and arms in REACH:
        big = anim != "atacar"
        r, thick = spec["arm"] + REACH[arms] + 3 * big, 9 if big else 5
        if side:
            slash(c, (mid(top + 3), top + 4), r, -140 if big else -112, 24 if anim == "fuerte" else 2, thick, rune)
        elif back:
            slash(c, (mid(top + 3), top + 4), r - 2, 40 if big else 22, -92, thick, rune)
        else:
            slash(c, (mid(top + 3) + 3, top + 4), r - 1, 230 if big else 196, 88, thick, rune)
    return c


def head(spec, view, blink, x, top, p):
    grid = spec[("face", "nape", "profile")[view]]
    hair, skin, beard, hat = spec["hair"], spec["skin"], spec.get("beard", WHITE), spec.get("hat", CLOTH)
    key = {"i": hair[0], "h": hair[1], "H": hair[2], "j": hair[3], "q": skin[0], "x": skin[1], "s": skin[2], "S": skin[3], "e": INK,
           "k": spec.get("brow", hair[0]), "y": tuple(int(a * 0.6 + b * 0.4) for a, b in zip(skin[0], RED[0])), "t": APRON[2], "T": APRON[1],
           "w": beard[0], "b": beard[1], "B": beard[2], "W": beard[3], "m": RED[0], "M": RED[1], "c": hat[0], "C": hat[1], "D": hat[2], "E": hat[3], "r": RED[1], "R": RED[2]}
    if blink:
        key["e"] = skin[1]
    layer = Canvas(SIZE, SIZE)
    w = max(len(r) for r in grid)
    dx = p["head"][0] * (-1 if view == 1 else 1) + spec["head_at"][2 if view == 2 else 0]
    hx = round(x) - w // 2 + dx
    hy = top - len(grid) + spec["head_at"][3 if view == 2 else 1] + p["head"][1]
    for y, row in enumerate(grid):
        for k, ch in enumerate(row):
            if ch != ".":
                layer.px(hx + k, hy + y, key[ch])
    return layer, hx, hy


ANIMS = {"quieto": 2, "parpadeo": 1, "andar": WALK, "atacar": 5, "herido": 2, "caer": 3, "muerto": 2, "esquivar": 2}
HERO = {"fuerte": 5, "empujar": 4, "volcar": 4, "lanzar": 5, "cargar": 4, "hoja": 5, "aliento": 3}


def sheet(name):
    """Dibuja todos los gestos, recorta cada fotograma y los coloca por filas en una hoja."""
    spec = CAST[name]
    strips, spots, index = {}, {}, {}
    for anim, count in (ANIMS | spec.get("anims", {})).items():
        index[anim] = []
        for view in range(3):
            row = []
            for i in range(count):
                blink = anim == "parpadeo"
                kind, seen = "quieto" if blink else anim, 2 if anim == "muerto" else view
                f = spec["draw"](seen, kind, i, blink) if "draw" in spec else draw(spec, seen, kind, i, blink)
                ys, xs = np.where(f.a[:, :, 3] > 0)
                x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
                if x0 == 0 or y0 == 0 or x1 == SIZE or y1 == SIZE:
                    print("se sale del cuadro:", name, anim, view, i)
                cut = f.a[y0:y1, x0:x1]
                key = (cut.shape, cut.tobytes())
                strips[key] = cut
                row.append((key, int(x0) - CX, int(y0) - FLOOR - 1))
            index[anim].append(row)
    x = y = tall = 0
    for key, cut in sorted(strips.items(), key=lambda pair: -pair[1].shape[0]):
        h, w = cut.shape[:2]
        if x + w > 1024:
            x, y, tall = 0, y + tall + 1, 0
        spots[key] = (x, y)
        x, tall = x + w + 1, max(tall, h)
    out = Canvas(1024, y + tall)
    for key, (px_, py) in spots.items():
        cut = strips[key]
        out.a[py:py + cut.shape[0], px_:px_ + cut.shape[1]] = cut
    out.save(name, "gente")
    book = {anim: [[[*spots[key], key[0][1], key[0][0], dx, dy] for key, dx, dy in row] for row in views] for anim, views in index.items()}
    with open(os.path.join(OUT, "gente", name + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"stride": spec["stride"], "frames": book}, f, separators=(",", ":"))
    return name


# --- Vestuario -------------------------------------------------------------

def jimena_detail(c, view, mid, top, hip, rows):
    x = round(mid(hip))
    if view == 1:
        c.rect(x - 4, hip - 3, 9, 1, APRON[1]); c.px(x, hip - 3, APRON[2])
        c.rect(x - 1, hip - 2, 1, 6, APRON[1]); c.rect(x + 1, hip - 2, 1, 4, APRON[0]); c.px(x - 2, hip - 2, APRON[2]); c.px(x + 2, hip - 2, APRON[1])
        return
    last = max(rows)
    for y in range(top + 3, last - 1):
        m = round(mid(y))
        if y < hip - 3:
            a, b = (m - 2, m + 2) if view == 0 else (m + 1, m + 3)
        else:
            l, r = rows[y]
            a, b = (l + 3, r - 3) if view == 0 else (round((l + r) / 2) + 1, r - 1)
        for i in range(a, b + 1):
            u = (i - a) / max(1, b - a)
            fold = view == 0 and y > hip and i in (a + 2, b - 2) and (y - hip) % 7 > 1
            c.px(i, y, APRON[1] if fold else APRON[2] if u < 0.55 else APRON[1] if u < 0.9 else APRON[0])
    c.rect(x - 4 if view == 0 else x - 3, hip - 3, 9 if view == 0 else 7, 1, APRON[0])
    x += -3 if view == 0 else 0  # tijeras al cinto
    c.px(x, hip - 2, IRON[1]); c.px(x, hip - 1, IRON[3]); c.px(x, hip, IRON[3]); c.px(x, hip + 1, IRON[3]); c.px(x, hip + 2, IRON[2]); c.px(x + 1, hip - 1, IRON[1])


def jimena_collar(c, view, cx, top):
    """Pañuelo rojo: lo primero que se ve de Jimena."""
    for y, half in ((top, 2), (top + 1, 3), (top + 2, 3), (top + 3, 1)):
        for x in range(cx - half, cx + half + 1):
            c.px(x, y, RED[2] if x < cx else RED[1] if x < cx + 2 else RED[0])
    if view == 0:
        c.px(cx + 1, top + 4, RED[1]); c.px(cx + 2, top + 5, RED[1])
    elif view == 2:
        c.px(cx - 4, top + 2, RED[1]); c.px(cx - 5, top + 3, RED[1]); c.px(cx - 5, top + 4, RED[0])


def orc_detail(c, view, mid, top, hip, rows):
    if view != 2:
        for i in range(15):  # correa cruzada
            y = top + 2 + i
            x = round(mid(y)) + (-7 + i if view == 0 else 7 - i)
            if y < hip - 1:
                c.px(x, y, LEATHER[3]); c.px(x, y + 1, LEATHER[2]); c.px(x, y + 2, LEATHER[0])
        if view == 0:  # costuras y un desgarrón
            m = round(mid(top + 9))
            for y in range(top + 8, hip - 2, 2):
                c.px(m + 4, y, LEATHER[0])
            c.rect(m - 4, hip - 6, 3, 1, ORC[2]); c.rect(m - 3, hip - 5, 2, 1, ORC[1])
    x = round(mid(hip))
    a, b = (x - 5, x + 5) if view == 2 else (x - 6, x + 6)
    c.rect(a, hip - 1, b - a + 1, 2, LEATHER[1]); c.rect(a, hip - 1, b - a + 1, 1, LEATHER[3]); c.rect(a, hip + 1, b - a + 1, 1, LEATHER[0])
    if view != 1:  # un cráneo pequeño al cinto
        s = x + 3 if view == 0 else x + 2
        c.rect(s - 1, hip - 1, 4, 3, APRON[2]); c.rect(s, hip + 2, 2, 1, APRON[1]); c.px(s, hip, INK); c.px(s + 2, hip, INK); c.px(s + 2, hip - 1, APRON[1])


def orc_mantle(c, view, mid, top):
    """Piel sobre los hombros: ensancha la silueta y tapa la unión del cuello."""
    x0, half = mid(top + 2), 8.5 if view != 2 else 6.5
    fringe = np.abs(np.sin(XS * 1.35 + 0.6)) * 2.4 + np.abs(np.sin(XS * 0.55)) * 1.6
    edge = 1 - np.clip(np.abs(XS - x0) / half, 0, 1) ** 2.4
    mask = (np.abs(XS - x0) <= half) & (YS >= top + 1 - edge * 2.5) & (YS <= top + 2.5 + fringe + edge * 1.2)
    value = 0.70 - (XS - x0) / half * 0.28 - (YS - top) * 0.09 + np.where(np.sin(XS * 1.35 + 0.6 + YS * 0.4) > 0.35, 0.16, -0.06)
    over(c, paint(mask, value, FUR), INK)


def dwarf_detail(c, view, mid, top, hip, rows):
    x = round(mid(hip))
    half = 6 if view == 2 else 7
    c.rect(x - half, hip - 3, half * 2 + 1, 3, LEATHER[1]); c.rect(x - half, hip - 3, half * 2 + 1, 1, LEATHER[3]); c.rect(x - half, hip, half * 2 + 1, 1, LEATHER[0])
    if view == 1:
        y = top + 3
        c.rect(x - 4, y, 9, 6, LEATHER[2]); c.rect(x - 4, y, 9, 1, LEATHER[3]); c.rect(x - 4, y + 5, 9, 1, LEATHER[0]); c.rect(x - 1, y + 2, 3, 2, IRON[2])
    elif view == 0:
        c.rect(x - 2, hip - 3, 5, 3, IRON[2]); c.rect(x - 2, hip - 3, 4, 1, IRON[3]); c.rect(x, hip - 2, 1, 1, LEATHER[0])
    else:
        c.rect(x - 3, hip - 1, 4, 4, LEATHER[2]); c.rect(x - 3, hip - 1, 4, 1, LEATHER[3])


def tome_detail(c, view, mid, top, hip, rows):
    last = max(rows)
    if view == 0:
        for y in range(top + 5, last):
            c.px(round(mid(y)) + 1, y, OCHRE[0])
        for y in (top + 7, top + 10):
            c.px(round(mid(y)) + 2, y, WOOD[1])
    x, y = (round(mid(hip)) + 3, hip) if view == 0 else (round(mid(hip)) - 4, hip + 1)  # remiendos
    c.rect(x, y, 3, 3, CLOTH[2]); c.px(x, y, CLOTH[3]); c.px(x + 2, y + 2, CLOTH[1])
    if view == 1:
        m = round(mid(top + 5))
        c.rect(m + 1, top + 5, 4, 3, CLOTH[2]); c.rect(m + 1, top + 5, 4, 1, CLOTH[3])


def tome_collar(c, view, mid, top):
    cx = round(mid(top))
    shift = 3 if view == 2 else 0
    half = 3 if view == 2 else 4
    for i in range(-half, half + 1):
        c.px(cx + i + shift, top + 1, MOSS[3 if i < 0 else 2]); c.px(cx + i + shift, top + 2, MOSS[2]); c.px(cx + i + shift, top + 3, MOSS[2 if i < 1 else 1])
    if view != 1:
        c.rect(cx - 3 + shift, top + 4, 2, 5, MOSS[2]); c.rect(cx - 3 + shift, top + 4, 1, 4, MOSS[3]); c.px(cx - 3 + shift, top + 9, MOSS[1])


JIMENA = {
    "leg": 13, "torso": 11, "shoulder": 4.6, "hip": 1.9, "stride": 4.8, "arm": 12, "arm_w": (3.6, 2.9, 2.4), "leg_w": (3.2, 2.8, 2.4), "boot": 3, "fist": 3,
    "front": [(0, 2.6), (0.14, 4.4), (0.35, 4.2), (0.72, 3.0), (1, 3.8)], "side": [(0, 1.8, 1.6), (0.35, 2.4, 3.0), (0.72, 2.2, 1.9), (1, 3.0, 2.2)],
    "sleeve": 0.72, "cushion": True, "head_at": (0, 2, 1, 2),
    "skin": SKIN, "hair": HAIR, "legs": TEAL, "boots": LEATHER, "torso_colors": TEAL, "sleeves": TEAL, "skirt": {"hem": 4, "top": 3.6, "flare": 3.6, "colors": TEAL},
    "detail": jimena_detail, "collar": jimena_collar, "loose": (1.0, 0.25),
    "rest": [dict(shift=1, feet=[(-3, 0), (3, -1)], W=(104, 82), O=(42, 146)), dict(feet=[(-2, 0), (2, 0)], W=(104, 66), O=(84, 50))],
    "face": [
        "....iHh....",
        "...hHjHi...",
        "...hHHhi...",
        "...ihhii...",
        "..hHjjHHh..",
        ".hHjjHHHHh.",
        ".hHHHHHHhh.",
        ".hHkSSShhh.",
        ".hhSSSSkhi.",
        ".hSeSSSexi.",
        ".hSxSSSxxi.",
        "..SSSsSsx..",
        "..sSSSyyx..",
        "...sSySx...",
        "....sxx....",
        "....xqx....",
    ],
    "nape": [
        "....iHh....",
        "...hHjHi...",
        "...hHHhi...",
        "..hiihiih..",
        ".hHHhihHHh.",
        ".hHjHHHHhh.",
        ".hHjHhHHhh.",
        ".hHHHhHhhi.",
        ".hHhHhHhhi.",
        ".ihhHhhhhi.",
        "..ihihhhi..",
        "...iihii...",
        "....sxx....",
        "....sxx....",
        "....sxx....",
        "....xqx....",
    ],
    "profile": [
        "..iHh........",
        ".hHjHi.......",
        ".hHHhi.......",
        ".iihhhHHh....",
        "...hHHjjHHh..",
        "..hHHjjHHHHh.",
        "..hHHHHHHHhS.",
        "..hHHHHHhSSS.",
        "..ihHHhhSSkk.",
        "..ihhixSSSeS.",
        "...ihixSSSxS.",
        "....iixSSSSS.",
        "......sSSyy..",
        "......xsSSs..",
        ".....xsx.....",
        ".....xqx.....",
    ],
}
ORCO = {
    "leg": 15, "torso": 17, "shoulder": 8.6, "hip": 3.4, "stride": 6.5, "arm": 18, "arm_w": (6.6, 5.0, 4.6), "leg_w": (6.2, 5.2, 4.4), "boot": 4.6, "fist": 5,
    "front": [(0, 5.0), (0.12, 8.6), (0.4, 8.6), (0.75, 6.2), (1, 6.0)], "side": [(0, 4, 3.4), (0.25, 6.4, 5.4), (0.6, 5.0, 5.4), (1, 4.6, 4.8)],
    "sleeve": 0.0, "pauldron": True, "bracer": LEATHER, "weapon": "espada", "head_at": (0, 5, 6, 4),
    "skin": ORC, "hair": NIGHT, "legs": CLOTH, "boots": LEATHER, "torso_colors": LEATHER, "sleeves": LEATHER, "detail": orc_detail, "mantle": orc_mantle, "loose": (0.45, 1.0),
    "rest": [dict(shift=-1, tilt=-1, feet=[(-5, 0), (6, -1)], W=(124, 86), O=(58, 100), weapon=112), dict(lean=3, feet=[(-4, 0), (3, 0)], W=(108, 62), O=(80, 52), weapon=52)],
    "face": [
        "......Hh.....",
        ".....hHhi....",
        ".....ihhi....",
        "....SSSSs....",
        "...SSSSSSs...",
        "..SSSSSSSss..",
        "..SkkSSSkkx..",
        "xSsqkkSkkqxsx",
        ".qsSeSsSexxq.",
        "..sSSxqxSsx..",
        ".sSSSSSSSSsx.",
        ".stSyyyyystx.",
        ".sTyxxxxxyTx.",
        "..sSSSSSSsx..",
        "...xxsssxq...",
    ],
    "nape": [
        "......Hh.....",
        ".....hHhi....",
        ".....hHhi....",
        "....shHhs....",
        "...SShHhis...",
        "..SSShHhixs..",
        "..SSSShhissx.",
        "xSSSSShhissxx",
        ".qsSSSShissq.",
        "..sSSSSisxx..",
        "..sSSSSSsxx..",
        "..xsSSSssxx..",
        "...xxxxxxq...",
        "....xxxxq....",
        ".............",
    ],
    "profile": [
        "..hHh..........",
        "..hHHhi........",
        "...ihhhi.......",
        "....SSSSSs.....",
        "...SSSSSSSs....",
        "..sSSSSSSSSs...",
        "..sSSSSSSkkkk..",
        "..xsqqsSSSkeS..",
        "..xqSxqsSSSSSs.",
        "..xxqxsSSSSSqs.",
        "...xxsSSSSSSSS.",
        "...xsSSSStSyyy.",
        "...xxsSSSTSSSS.",
        "....xxsSSSSSS..",
        ".....xxxxxx....",
    ],
}
ENANO = {
    "leg": 7, "torso": 11, "shoulder": 7.0, "hip": 3.6, "stride": 3.6, "arm": 11, "arm_w": (5.6, 4.6, 4.0), "leg_w": (5.4, 5.0, 4.4), "boot": 4, "fist": 4,
    "front": [(0, 4.6), (0.15, 7.0), (0.55, 7.4), (1, 7.0)], "side": [(0, 3.6, 3.0), (0.3, 5.0, 5.0), (0.7, 4.8, 6.4), (1, 4.6, 5.6)],
    "sleeve": 0.5, "mail": True, "bracer": LEATHER, "weapon": "hacha", "edge": -1, "head_at": (0, 5, 2, 5),
    "skin": TAN, "hair": GINGER_DARK, "beard": GINGER, "legs": CLOTH, "boots": LEATHER, "torso_colors": IRON, "sleeves": IRON,
    "skirt": {"hem": 5, "top": 7.0, "flare": 1.2, "colors": WINE, "ragged": True}, "detail": dwarf_detail, "loose": (0.12, 0.8), "hide_back": ("O",),
    "rest": [dict(shift=1, feet=[(-5, 0), (5, -1)], W=(128, -74), O=(54, 138), weapon=-100), dict(lean=1, feet=[(-3, 0), (3, 0)], W=(88, 2), O=(84, 50), weapon=-80)],
    "face": [
        "....hHHHh....",
        "..hHHjjHHHh..",
        ".hHHjjHHHHHh.",
        ".hHhSSSSShHh.",
        ".hhkkSSSkkhh.",
        ".hSSkkSkkSsh.",
        ".hxSeSSSesxh.",
        ".ixSSsSxSSxi.",
        ".bBWWSsxWWBb.",
        ".bWWBWWWBWBb.",
        ".bWBWyyyWBBw.",
        ".bBWBBWBWBbw.",
        ".wbBWBWWBBbw.",
        "..bBBWBWBbw..",
        "..wbBWBBbbw..",
        "...bBBWBbw...",
        "...wbrRrbw...",
        "....wbBbw....",
        ".....wbw.....",
    ],
    "nape": [
        "....hHHHh....",
        "..hHHjjHHHh..",
        ".hHHjjHHHHHh.",
        ".hHjjHHHHHhh.",
        ".hHHHHHHHHhh.",
        ".hHHhHHhHHhi.",
        ".hHhHHhHHhhi.",
        ".ihHHhHHhhii.",
        ".xihhHHhhhix.",
        "...ihHhhhi...",
        "....ihHhi....",
        ".....hHh.....",
        ".....ihi.....",
        ".....hHh.....",
        ".....rRr.....",
        ".....hHi.....",
        "......i......",
        ".............",
        ".............",
    ],
    "profile": [
        "...hHHHh.....",
        "..hHjjHHHh...",
        ".hHjjHHHHHh..",
        ".hHHHHHhSSS..",
        ".hHHhhhSkkk..",
        ".hHhshSSkeS..",
        ".hhixsSSSSSS.",
        ".ihhbBWWsWWx.",
        "..ibBWWBWWWW.",
        "..ibBBWBWyyB.",
        "...bBBWBWBBb.",
        "...wbBBWBBBb.",
        "....bBBWBBbw.",
        ".....bBWBBb..",
        ".....wbrRrb..",
        "......wbBbw..",
        ".......wbw...",
        ".............",
        ".............",
    ],
}
TOME = {
    "leg": 11, "torso": 12, "shoulder": 4.6, "hip": 2.2, "stride": 3.4, "arm": 11, "arm_w": (3.6, 3.0, 2.6), "leg_w": (3.4, 3.0, 2.6), "boot": 3, "fist": 3,
    "front": [(0, 3.4), (0.15, 5.0), (0.6, 4.4), (1, 4.4)], "side": [(0, 4.6, 0.6), (0.25, 5.6, 1.6), (0.65, 3.6, 2.8), (1, 3.2, 3.0)],
    "sleeve": 0.85, "weapon": "baston", "head_at": (0, 6, 4, 6),
    "skin": SKIN, "hair": WHITE, "beard": WHITE, "brow": WHITE[3], "hat": EARTH[:4], "legs": CLOTH, "boots": LEATHER, "torso_colors": OCHRE, "sleeves": OCHRE,
    "skirt": {"hem": 7, "top": 4.4, "flare": 1.8, "colors": OCHRE, "ragged": True}, "detail": tome_detail, "mantle": tome_collar, "loose": (0.15, 0.7), "hide_back": ("O", "W"),
    "rest": [dict(tilt=1, feet=[(-3, 0), (3, 0)], W=(112, 38), O=(82, 150), weapon=90), dict(lean=5, feet=[(-3, 0), (1, 0)], W=(74, 28), O=(92, 40), weapon=90)],
    "face": [
        "....CDDC...",
        "..CDEEDDC..",
        ".CDEEDDDCC.",
        ".cCCCCCCcc.",
        ".HSSSSSSxh.",
        ".HWWSSWWxh.",
        ".hSeSSSexh.",
        ".hxxSsSxxh.",
        "..BWWxWWb..",
        "..BWyyyWb..",
        "..bBWWBbw..",
        "...bBWbw...",
        "....bBw....",
    ],
    "nape": [
        "....CDDC...",
        "..CDEEDDC..",
        ".CDEEDDDCC.",
        ".cCCCCCCcc.",
        ".HHjHHHhhi.",
        ".HjHHhHhhi.",
        ".hHhHhhhii.",
        "..hhxSsxi..",
        "...sSsxx...",
        "...xsxx....",
        "...xsxx....",
        "...........",
        "...........",
    ],
    "profile": [
        "...CDDC.....",
        "..CDEEDDC...",
        ".CDEEDDDDC..",
        ".cCCCCCCCcc.",
        ".HHhSSSSSS..",
        ".HHhsSSSWW..",
        ".hHhxSSSeS..",
        "..hixsSSSSS.",
        "...hbWWsWW..",
        "....bBWWyy..",
        ".....bBWWB..",
        "......bBWb..",
        ".......bb...",
    ],
}


def soldier_detail(c, view, mid, top, hip, rows):
    x = round(mid(hip))
    if view != 2:  # sobrevesta con una franja
        for y in range(top + 2, max(rows) - 1):
            m, half = round(mid(y)), 3 if y < hip - 2 else 4
            c.rect(m - half, y, half * 2 + 1, 1, WINE[2]); c.px(m - half, y, WINE[3]); c.px(m + half, y, WINE[1])
            if view == 0 and top + 4 <= y <= top + 9:
                c.px(m, y, OCHRE[3])
        if view == 0:
            c.rect(round(mid(top + 6)) - 1, top + 6, 3, 1, OCHRE[3])
    half = 4 if view == 2 else 5
    c.rect(x - half, hip - 3, half * 2 + 1, 2, LEATHER[1]); c.rect(x - half, hip - 3, half * 2 + 1, 1, LEATHER[3])


def bandit_detail(c, view, mid, top, hip, rows):
    x = round(mid(hip))
    half = 4 if view == 2 else 5
    for y in (top + 5, top + 8):
        m = round(mid(y))
        c.rect(m - half + 1, y, half * 2 - 1, 1, LEATHER[0])
    c.rect(x - half, hip - 3, half * 2 + 1, 2, OCHRE[1]); c.rect(x - half, hip - 3, half * 2 + 1, 1, OCHRE[2])
    if view == 0:
        c.rect(x + 2, hip - 2, 2, 5, OCHRE[1]); c.px(x + 2, hip - 2, OCHRE[3])


HUMAN = {
    "leg": 12, "torso": 12, "shoulder": 5.6, "hip": 2.4, "stride": 4.8, "arm": 12, "arm_w": (4.4, 3.6, 3.0), "leg_w": (4.2, 3.6, 3.2), "boot": 4, "fist": 3,
    "front": [(0, 3.2), (0.14, 5.4), (0.4, 5.4), (0.78, 4.2), (1, 4.6)], "side": [(0, 2.6, 2.0), (0.3, 3.4, 3.4), (0.75, 2.8, 2.8), (1, 3.2, 2.8)],
    "skin": SKIN, "hair": HAIR, "legs": CLOTH, "boots": LEATHER, "loose": (0.6, 1.0),
}
SOLDADO = HUMAN | {
    "sleeve": 0.6, "mail": True, "bracer": LEATHER, "weapon": "recta", "head_at": (0, 3, 1, 3), "hat": IRON, "torso_colors": IRON, "sleeves": IRON,
    "skirt": {"hem": 8, "top": 4.6, "flare": 1.4, "colors": WINE}, "detail": soldier_detail,
    "rest": [dict(shift=-1, feet=[(-4, 0), (4, -1)], W=(118, 74), O=(66, 104), weapon=122), dict(lean=1, feet=[(-3, 0), (3, 0)], W=(106, 50), O=(80, 40), weapon=38)],
    "face": [
        "....cDc....",
        "...DEEDC...",
        "..DEEDDCc..",
        ".DEEDDDDCc.",
        ".DEDDDDCCc.",
        ".cccCDcccc.",
        ".CkkCDkkxc.",
        ".CSeSDSexc.",
        ".CSSSCSxxc.",
        ".cSSSsSsxc.",
        "..sSyyysx..",
        "...sSSsx...",
        "....sxx....",
        "....xqx....",
    ],
    "nape": [
        "....cDc....",
        "...DEEDC...",
        "..DEEDDCc..",
        ".DEEDDDDCc.",
        ".DEDDDDCCc.",
        ".DDDDDDCCc.",
        ".CDDDDCCCc.",
        ".CDDDDCCcc.",
        ".cCDDCCCcc.",
        ".ccCCCCccc.",
        "..iihhhii..",
        "...ixxxi...",
        "....sxx....",
        "....xqx....",
    ],
    "profile": [
        "....cDc.....",
        "...DEEDC....",
        "..DEEDDDCc..",
        ".DEEDDDDDCc.",
        ".DEDDDDDCCc.",
        ".cccccccCCc.",
        ".CDDCsSkkCc.",
        ".CDDCsSSeSc.",
        ".cDDCsSSSSS.",
        "..cCCsSSSS..",
        "..iccxsSyy..",
        "...iixsSs...",
        "....xsx.....",
        "....xqx.....",
    ],
}
BANDIDO = HUMAN | {
    "leg": 13, "torso": 11, "shoulder": 4.7, "hip": 2.2, "stride": 5.2, "arm_w": (3.8, 3.0, 2.6), "leg_w": (3.6, 3.0, 2.6), "boot": 3.4,
    "front": [(0, 2.8), (0.14, 4.6), (0.4, 4.4), (0.78, 3.4), (1, 3.8)], "side": [(0, 2.6, 1.6), (0.3, 3.4, 2.6), (0.75, 2.4, 2.4), (1, 2.8, 2.4)],
    "sleeve": 0.9, "weapon": "punal", "head_at": (0, 4, 3, 4), "hat": MOSS, "torso_colors": LEATHER, "sleeves": CLOTH, "legs": EARTH[:4],
    "skirt": {"hem": 9, "top": 3.9, "flare": 2.4, "colors": MOSS, "ragged": True}, "detail": bandit_detail,
    "rest": [dict(shift=1, crouch=0, tilt=1, feet=[(-5, 0), (4, -1)], W=(134, 40), O=(50, 118), weapon=62), dict(lean=5, feet=[(-5, 0), (4, 0)], W=(112, 12), O=(66, 8), weapon=-18)],
    "face": [
        "....CDDc...",
        "...DEEDCc..",
        "..DEEDDDCc.",
        ".DEEDDDDCc.",
        ".DEDccccCc.",
        ".DDcxxxxcc.",
        ".DcxkxxkCc.",
        ".DcSeSSecc.",
        ".DcmMMMmcc.",
        ".CcMMMmmcc.",
        ".CCcMMmcCc.",
        "..CCcmcCc..",
        "..cCCCCcc..",
        "...ccccc...",
    ],
    "nape": [
        "....CDDc...",
        "...DEEDCc..",
        "..DEEDDDCc.",
        ".DEEDDDDCc.",
        ".DEDDDDCCc.",
        ".DEDDDDCCc.",
        ".DDDDDCCCc.",
        ".DDDCDDCCc.",
        ".DDCDDCCcc.",
        ".CDDDCCCcc.",
        ".CCDDCCCcc.",
        "..CCDCCcc..",
        "..cCCCCcc..",
        "...ccccc...",
    ],
    "profile": [
        "..cDDCc.....",
        ".cDEEDDCc...",
        ".DEEDDDDCc..",
        ".DEDDDDDDCc.",
        ".DEDDDcccCc.",
        ".DDDDcxxxcc.",
        ".DDDDcxSkkc.",
        ".DDDCcxSSe..",
        ".CDDCcmMMMM.",
        ".CDDCcmMMMm.",
        ".CCDDCcmMm..",
        "..CCDDCcc...",
        "..cCCCCc....",
        "...ccccc....",
    ],
}


def bare_detail(c, view, mid, top, hip, rows):
    """Barriga al aire con tirantes y una cicatriz cosida."""
    skin = ORCO_GRIS["skin"]
    for s_ in ((-1, 1) if view != 2 else (0,)):
        for y in range(top + 2, hip - 1):
            x = round(mid(y)) + s_ * (5 - (y - top) // 6)
            c.px(x, y, LEATHER[1]); c.px(x + 1, y, LEATHER[2])
    if view == 0:
        m = round(mid(top + 8))
        c.rect(m - 3, top + 7, 7, 1, skin[1]); c.px(m, hip - 5, skin[0]); c.rect(m - 2, hip - 2, 5, 1, skin[1])
        for k in range(5):
            c.px(m - 3 + k, hip - 8 + k // 2, RED[0]); c.px(m - 3 + k, hip - 9 + k // 2 + 2 * (k % 2), skin[0])
    x = round(mid(hip))
    half = 7 if view != 2 else 6
    c.rect(x - half, hip, half * 2 + 1, 2, LEATHER[1]); c.rect(x - half, hip, half * 2 + 1, 1, LEATHER[3])


def capped(grid, rows):
    """La misma cabeza con otra parte de arriba, línea a línea."""
    return rows + grid[len(rows):]


ORCO_GRIS = ORCO | {
    "leg": 12, "torso": 17, "shoulder": 8.8, "hip": 3.8, "stride": 5.6, "arm": 17, "arm_w": (6.8, 5.6, 5.0),
    "front": [(0, 5.0), (0.12, 8.4), (0.4, 8.8), (0.8, 9.2), (1, 7.6)], "side": [(0, 4, 3.2), (0.25, 6.4, 5.2), (0.7, 5.6, 8.6), (1, 5.0, 6.6)],
    "skin": ramp("2d3036 4c5358 6f7974 9ba391"), "pauldron": False, "weapon": "maza", "torso_colors": ramp("2d3036 4c5358 6f7974 9ba391"), "bracer": CLOTH, "legs": LEATHER, "boots": NIGHT,
    "hat": IRON, "detail": bare_detail,
    "rest": [dict(shift=1, tilt=1, feet=[(-6, 0), (5, -1)], W=(126, 88), O=(50, 112), weapon=116), dict(lean=2, feet=[(-4, 0), (3, 0)], W=(108, 60), O=(80, 40), weapon=46)],
    "face": capped(ORCO["face"], [".............", ".............", ".....DDC.....", "...DEEDDCc...", "..DEEDDDDCc..", "..cCCCCCCcc.."]),
    "nape": capped(ORCO["nape"], [".............", ".............", ".....DDC.....", "...DEEDDCc...", "..DEEDDDDCc..", "..DEDDDDCCc..", "..cCCCCCCcc..", "xSSSSSsssssxx", ".qsSSSssssxq.", "..sSSSsssxx.."]),
    "profile": capped(ORCO["profile"], ["...............", "...............", ".....DDDC......", "...DEEDDDCc....", "..DEEDDDDDCc...", "..cCCCCCCCCcc.."]),
}


# --- Un cuerpo de cuatro patas ----------------------------------------------

PELT = ramp("1b1a22 36353f 57545b 85807c")


def beast(view, anim="quieto", i=0, blink=False):
    """Lobo hambriento: mismo trazo que las personas, con lomo, cuatro patas y cabeza baja."""
    c = Canvas(SIZE, SIZE)
    phase = math.tau * i / WALK if anim == "andar" else None
    breath = 1 if anim == "quieto" and i == 1 else 0
    x, y = CX, FLOOR
    if anim == "muerto":
        d = 1 if i == 0 else -1  # de costado, con las patas estiradas hacia quien mira
        for px_, far in ((-8, 1), (9, 1), (-12, 0), (5, 0)):
            over(c, limb([(x + d * px_, y - 7), (x + d * (px_ + 6), y - 3 - far), (x + d * (px_ + 8), y + 2 - far * 2)], (5, 3, 2.2), PELT, 0.25 * far), PELT[0])
        over(c, limb([(x - d * 13, y - 8), (x - d * 20, y - 5), (x - d * 26, y - 1)], (4.4, 4, 1.6), PELT), PELT[0])
        over(c, limb([(x - d * 11, y - 9), (x, y - 9), (x + d * 9, y - 9)], (9, 8, 12), PELT), PELT[0])
        for k in range(4):
            c.rect(x + d * (4 - k * 3), y - 11 + k // 2, 1, 6 - k // 2, PELT[1])
        for k in range(12):
            c.rect(x + d * (13 - k * 2), y - 16 + (k * 5 % 3) + k * 0.25, 1, 3, PELT[2 if k % 2 else 1])
        over(c, limb([(x + d * 12, y - 8), (x + d * 18, y - 4)], (9, 7.4), PELT), None)
        over(c, limb([(x + d * 18, y - 4), (x + d * 27, y - 1)], (7.4, 3.4), PELT), PELT[0])
        c.rect(x + d * 16, y - 10, 2, 3, PELT[1]); c.px(x + d * 20, y - 5, INK); c.px(x + d * 21, y - 4, INK)
        c.rect(min(x + d * 22, x + d * 27), y + 1, 6, 1, RED[0]); c.px(x + d * 25, y + 2, RED[1])
    elif view == 2:
        lunge = {0: -3, 1: -6, 2: 9, 3: 8, 4: 2}.get(i, 0) if anim == "atacar" else -4 if anim == "herido" else 0
        low = {0: 2, 1: 5, 2: 0, 3: 2, 4: 1}.get(i, 0) if anim == "atacar" else 3 if anim == "herido" else 9 if anim == "caer" else 0
        bob = round(abs(math.sin(phase))) if phase is not None else 0
        hip, chest = (x - 11 + lunge * 0.5, y - 18 - bob + low * 0.6), (x + 7 + lunge, y - 18 - bob + low + breath)
        for at, back_leg, far, turn in ((hip, 1, 1, 0.0), (chest, 0, 1, math.pi), (hip, 1, 0, math.pi), (chest, 0, 0, 0.0)):
            step = 6.5 * math.cos(phase + turn) if phase is not None else (2 if far else -1)
            lift = 3.5 * max(0, -math.sin(phase + turn)) if phase is not None else 0
            if anim == "atacar" and i in (2, 3):
                step, lift = (-7, 0) if back_leg else (10, 9 - far * 2 if i == 2 else 1)
            foot = (x + (at[0] - x) + step - lunge * 0.4 * back_leg, y - 1 - lift)
            hock = ((at[0] + foot[0]) / 2 + (-3.5 if back_leg else 1.5), (at[1] + foot[1]) / 2 + 1.5)
            over(c, limb([(at[0], at[1] + 1), hock, foot], (6.5 if back_leg else 5, 3, 2.2), PELT, 0.28 * far), PELT[0])
            over(c, limb([foot, (foot[0] + 2.2, foot[1])], (2.4, 2.0), PELT, 0.28 * far))
        wag = math.sin(phase) * 1.5 if phase is not None else breath
        over(c, limb([(hip[0] - 3, hip[1] - 1), (hip[0] - 9, hip[1] + 4 + wag), (hip[0] - 12, hip[1] + 11 + wag)], (4.4, 4.4, 1.6), PELT), PELT[0])
        waist = ((hip[0] + chest[0]) / 2, (hip[1] + chest[1]) / 2 - 1.5)
        over(c, limb([hip, waist, chest], (9, 7.5, 13), PELT), PELT[0])
        for k in range(4):  # costillas
            for t in range(6 - k // 2):
                c.px(round(chest[0]) - 4 - k * 3 - (t > 3), round(chest[1]) - 2 + t + k // 2, PELT[1])
        for k in range(13):  # crin erizada
            px_ = chest[0] + 5 - k * 1.7
            c.rect(px_, chest[1] - 7 - (k * 5 % 3) + k * 0.12, 1, 3, PELT[2 if k % 2 else 1])
        nod = {0: 1, 1: 3, 2: -1, 3: 2}.get(i, 0) if anim == "atacar" else 5 if anim == "herido" else 4 if anim == "caer" else breath
        neck, skull = (chest[0] + 4, chest[1] - 3), (chest[0] + 11, chest[1] - 6 + nod)
        over(c, limb([neck, skull], (10, 7.5), PELT), None)
        jaw = 3 if anim == "atacar" and i in (1, 2) else 0
        if jaw:
            over(c, limb([(skull[0] + 1, skull[1] + 2), (skull[0] + 8, skull[1] + 3 + jaw)], (3.4, 1.8), PELT, 0.2), INK)
            for k in (4, 6, 8):
                c.px(skull[0] + k, skull[1] + 3, APRON[2])
        over(c, limb([skull, (skull[0] + 9.5, skull[1] + 1.5 - jaw * 0.4)], (7.6, 3.4), PELT), PELT[0])
        for ex, far in ((1, 1), (-2, 0)):
            c.rect(skull[0] + ex, skull[1] - 5, 2, 2, PELT[2 - far]); c.px(skull[0] + ex, skull[1] - 6, PELT[2 - far])
        c.px(skull[0] + 10, skull[1] + 1 - jaw * 0.4, INK); c.px(skull[0] + 10, skull[1] - jaw * 0.4, INK)
        c.px(skull[0] + 3, skull[1] - 1, PELT[0] if blink else OCHRE[3]); c.px(skull[0] + 2, skull[1] - 2, PELT[0]); c.px(skull[0] + 3, skull[1] - 2, PELT[0])
    else:
        low = {0: 1, 1: 4, 2: 0, 3: 1}.get(i, 0) if anim == "atacar" else 3 if anim == "herido" else 7 if anim == "caer" else 0
        reach = (0, -2, 6, 4, 0)[i] if anim == "atacar" else 0
        reach = -reach if view == 1 else reach
        for s_, far in ((-1, 1), (1, 1), (-1, 0), (1, 0)):
            q = (phase or 0) + (0 if (s_ > 0) == bool(far) else math.pi)
            lift = 3 * max(0, -math.sin(q)) if phase is not None else 0
            foot = (x + s_ * (6.6 if far else 4.6), y - 1 - far * 4 - lift + (0 if far else max(0, reach)))
            over(c, limb([(x + s_ * 4.6, y - 12 + low), (x + s_ * 5.6, y - 7 + low * 0.5), foot], (6, 3.4, 2.8), PELT, 0.26 * far), PELT[0])
        # grupa detrás y pecho delante, más ancho que la cabeza
        over(c, limb([(x, y - 20 + low), (x, y - 16 + low)], (13, 14.5), PELT, 0.12), PELT[0])
        for k in range(-7, 8):
            c.rect(x + k, y - 28 + low + abs(k) * 0.9 - (k * 5 % 3), 1, 4, PELT[2 if k < 1 else 1])
        if view == 1:
            over(c, limb([(x, y - 25 + low + reach * 0.5), (x, y - 23 + low)], (8, 8.6), PELT), PELT[0])
            over(c, limb([(x, y - 19 + low), (x, y - 14 + low)], (12, 12.5), PELT), PELT[0])
            over(c, limb([(x, y - 19 + low), (x + 1.5, y - 11 + low), (x, y - 4 + low)], (4.4, 5.4, 1.8), PELT, -0.12), PELT[0])
            hy = y - 25 + low + reach * 0.5
        else:
            hy = y - 16 + low + reach + breath
            over(c, limb([(x - 1.2, hy - 1), (x + 1.2, hy - 1)], (9.6, 9.6), PELT, -0.06), INK)
            over(c, limb([(x, hy + 2), (x, hy + 6.5)], (5.6, 3.8), PELT, -0.18), PELT[0])
        for s_ in (-1, 1):  # orejas en punta
            for k in range(5):
                c.rect(x + s_ * (4 + k // 3) - (1 if s_ < 0 and k < 3 else 0), hy - 5 - k, 2 if k < 3 else 1, 1, PELT[2 if s_ < 0 else 1])
        if view == 0:
            for s_ in (-1, 1):
                c.px(x + s_ * 4, hy - 6, PELT[0])
                c.rect(x + (2 if s_ > 0 else -3), hy - 1, 2, 1, PELT[0] if blink else OCHRE[3]); c.rect(x + (2 if s_ > 0 else -4), hy - 2, 3, 1, PELT[0])
            c.rect(x - 1, hy + 6, 3, 2, INK)
            if anim == "atacar" and i in (1, 2, 3):
                c.rect(x - 2, hy + 9, 5, 3, RED[0]); c.px(x - 2, hy + 9, APRON[2]); c.px(x + 2, hy + 9, APRON[2]); c.px(x, hy + 11, APRON[2])
    solid = c.a[:, :, 3] > 0
    c.a[grow(solid) & ~solid] = (*INK, 255)
    return c


LOBO = {"draw": beast, "stride": 8.0}


# --- Los demás del prólogo ----------------------------------------------------

def hero_detail(c, view, mid, top, hip, rows):
    """Chaleco de cuero, morral en bandolera y cinto: ropa de labrar, no de guerra."""
    x = round(mid(hip))
    if view != 1:
        for y in range(top + 2, hip - 2):
            m = round(mid(y))
            for s_ in ((-1, 1) if view == 0 else (1,)):
                for k in range(2, 5):
                    c.px(m + s_ * k + (0 if view == 0 else -1), y, LEATHER[3 if s_ < 0 and k == 4 else 2 if k > 2 else 1])
    for k in range(hip - top - 2):  # correa
        y = top + 2 + k
        m = round(mid(y))
        at = m + (4 - k * 9 // max(1, hip - top - 3)) * (1 if view == 0 else -1) if view != 2 else m + 2 - k // 3
        c.px(at, y, STRAW[1]); c.px(at + 1, y, STRAW[2])
    half = 4 if view == 2 else 5
    c.rect(x - half, hip - 3, half * 2 + 1, 2, LEATHER[1]); c.rect(x - half, hip - 3, half * 2 + 1, 1, LEATHER[3])
    if view == 0:
        c.rect(x - 1, hip - 3, 2, 2, IRON[3])
    bag = {0: (x - 8, hip - 1), 1: (x + 3, hip - 1), 2: (x - 5, hip - 1)}[view]
    c.rect(*bag, 6, 6, STRAW[1]); c.rect(*bag, 6, 1, STRAW[3]); c.rect(bag[0], bag[1] + 3, 6, 1, STRAW[0]); c.px(bag[0] + 2, bag[1] + 3, IRON[3])


def scarf(colors, wide=4, tail=True):
    def collar(c, view, cx, top):
        for y, half in ((top, wide - 1), (top + 1, wide), (top + 2, wide - 1)):
            for x in range(cx - half, cx + half + 1):
                c.px(x, y, colors[3 if x < cx - 1 else 2 if x < cx + 2 else 1])
        if tail:
            for k in range(6):
                x = {0: cx + 2, 1: cx - 2, 2: cx - wide - k // 3}[view]
                c.px(x, top + 3 + k, colors[2]); c.px(x + 1, top + 3 + k, colors[1])
    return collar


HUMANO = HUMAN | {
    "sleeve": 0.85, "weapon": "recta", "head_at": (0, 3, 1, 3), "torso_colors": BLUE, "sleeves": BLUE, "bracer": LEATHER, "legs": EARTH[:4],
    "skirt": {"hem": 9, "top": 4.6, "flare": 1.6, "colors": BLUE, "ragged": True}, "detail": hero_detail, "collar": scarf(OCHRE),
    "rest": [dict(shift=-1, feet=[(-4, 0), (4, -1)], W=(116, 78), O=(64, 108), weapon=118), dict(lean=1, feet=[(-3, 0), (3, 0)], W=(104, 56), O=(82, 48), weapon=44)],
    "face": [
        "....hHh....",
        "..hHjHHhi..",
        ".hHjjHHHhi.",
        ".hHjHHhHHh.",
        ".hHhHhhHhi.",
        ".ihsShSsxi.",
        ".hkkSSkkxh.",
        ".sSeSSSexx.",
        ".xSSSsSsxx.",
        "..SSSssSx..",
        "..xSyyysx..",
        "...xsSxq...",
        "....sxx....",
        "....xqx....",
    ],
    "nape": [
        "....hHh....",
        "..hHjHHhi..",
        ".hHjjHHHhi.",
        ".hHjHHHHHh.",
        ".hHHHhHHhi.",
        ".hHhHHhHhi.",
        ".ihHhHhhhi.",
        ".xihHhhhix.",
        "..ihhihhi..",
        "..xihihix..",
        "...xssxx...",
        "....sxx....",
        "....sxx....",
        "....xqx....",
    ],
    "profile": [
        "...hHHh.....",
        "..hHjjHHh...",
        ".hHjjHHHHhi.",
        ".hHjHHHHhHh.",
        ".hHHHHhhhHi.",
        ".hHhHhsSShi.",
        ".ihhhxSSkk..",
        ".ihixsSSeS..",
        "..ihxsSSSSS.",
        "..iisSSSSs..",
        "...qxsSyy...",
        "....qxsSs...",
        "....xsx.....",
        "....xqx.....",
    ],
}


def archer_detail(c, view, mid, top, hip, rows):
    x = round(mid(hip))
    half = 3 if view == 2 else 4
    for y in range(top + 3, hip - 2, 3):
        m = round(mid(y))
        c.rect(m - 1, y, 3, 1, LEATHER[0 if view == 0 else 1])
    c.rect(x - half, hip - 3, half * 2 + 1, 2, LEATHER[1]); c.rect(x - half, hip - 3, half * 2 + 1, 1, LEATHER[3])
    if view != 0:  # carcaj a la espalda
        base = (round(mid(top + 6)) + (1 if view == 1 else -6), top + 1)
        for k in range(11):
            c.rect(base[0] - k // 4 * (1 if view == 1 else 0), base[1] + k, 4, 1, LEATHER[3 if k in (1, 9) else 2]); c.px(base[0] + 3 - k // 4 * (1 if view == 1 else 0), base[1] + k, LEATHER[0])
        for k, tall in ((0, 3), (2, 4), (3, 2)):
            c.rect(base[0] + k, base[1] - tall, 1, tall, APRON[2 if k != 2 else 1])


def archer_mantle(c, view, mid, top):
    """Capucha caída sobre los hombros."""
    x0, half = mid(top + 2), 6 if view != 2 else 5
    edge = 1 - np.clip(np.abs(XS - x0) / half, 0, 1) ** 2.2
    drop = 5 if view == 1 else 2.6
    mask = (np.abs(XS - x0) <= half) & (YS >= top - edge * 1.5) & (YS <= top + 1.6 + edge * drop)
    over(c, paint(mask, 0.8 - (XS - x0) / half * 0.32 - (YS - top) * 0.07, MOSS), INK)
    if view == 0:  # las plumas asoman por encima del hombro
        for k, tall in ((4, 4), (6, 5), (7, 3)):
            c.rect(round(x0) + k, top - tall, 1, tall, APRON[2 if k != 6 else 1])


ARQUERA = HUMAN | {
    "leg": 13, "torso": 11, "shoulder": 4.4, "hip": 2.1, "arm_w": (3.4, 2.8, 2.4), "leg_w": (3.6, 3.0, 2.6), "boot": 3.4,
    "front": [(0, 2.8), (0.14, 4.4), (0.4, 4.2), (0.74, 3.2), (1, 3.9)], "side": [(0, 2.0, 1.6), (0.35, 2.6, 3.0), (0.74, 2.2, 2.0), (1, 3.0, 2.4)],
    "sleeve": 0.9, "weapon": "punal", "offhand": "arco", "bracer": LEATHER, "head_at": (0, 3, 1, 3), "torso_colors": LEATHER, "sleeves": MOSS, "legs": CLOTH, "hair": STRAW,
    "skirt": {"hem": 9, "top": 4.0, "flare": 1.8, "colors": MOSS, "ragged": True}, "detail": archer_detail, "mantle": archer_mantle,
    "rest": [dict(shift=1, feet=[(-4, 0), (3, -1)], W=(112, 60), O=(64, 104), weapon=100, bow=22), dict(lean=1, feet=[(-3, 0), (3, 0)], W=(104, 60), O=(70, 30), weapon=40, bow=20)],
    "face": [
        "....hHHh...",
        "..hHjjHHh..",
        ".hHjjHHHHh.",
        ".hHjHHHhHh.",
        ".hHhSSShhh.",
        ".hhSSSSSxh.",
        ".hkkSSkkxh.",
        ".hSeSSSexh.",
        ".hSSSsSsxi.",
        ".hSSSssSxHh",
        "..sSyyysxHj",
        "...sSSsx.hH",
        "....sxx..Hh",
        "....xqx..hi",
    ],
    "nape": [
        "....hHHh...",
        "..hHjjHHh..",
        ".hHjjHHHHh.",
        ".hHjHHHHhh.",
        ".hHHHhHhhh.",
        ".hHhHHhHhi.",
        ".ihHhHhhhi.",
        "..ihHHhhi..",
        "...ihHhi...",
        "....hHh....",
        "....iHi....",
        "....hjh....",
        "....hHh....",
        "....ihi....",
    ],
    "profile": [
        "...hHHh.....",
        "..hHjjHHh...",
        ".hHjjHHHHh..",
        ".hHjHHHhSSs.",
        ".hHHHhhSSSS.",
        ".hHhHhsSSkk.",
        ".ihHhxsSSeS.",
        ".ihhhxsSSSS.",
        "..iHhxsSSs..",
        "..hHhixSyy..",
        "..Hj.qxsSs..",
        "..hH..xsx...",
        "..ih..xqx...",
        "............",
    ],
}


def boss_detail(c, view, mid, top, hip, rows):
    """Casaca abierta con botones de oro y la porra colgada."""
    x = round(mid(hip))
    if view != 1:
        for y in range(top + 3, max(rows)):
            m = round(mid(y)) + (0 if view == 0 else 3)
            half = 1 if y < hip - 2 else 2
            c.rect(m - half, y, half * 2 + 1, 1, NIGHT[2] if y < hip - 2 else NIGHT[1]); c.px(m - half - 1, y, PLUM[3]); c.px(m + half + 1, y, PLUM[0])
        for y in range(top + 5, hip - 3, 3):
            c.px(round(mid(y)) - 2 if view == 0 else round(mid(y)) + 1, y, OCHRE[3])
    else:
        for y in range(hip - 1, max(rows)):  # corte de la casaca por detrás
            c.px(x, y, PLUM[0])
    half = 5 if view == 2 else 6
    c.rect(x - half, hip - 3, half * 2 + 1, 2, LEATHER[1]); c.rect(x - half, hip - 3, half * 2 + 1, 1, LEATHER[3])
    if view == 0:
        c.rect(x - 1, hip - 4, 3, 3, OCHRE[3]); c.px(x, hip - 3, LEATHER[0])


def boss_mantle(c, view, mid, top):
    """Cuello de piel."""
    x0, half = mid(top + 2), 7.5 if view != 2 else 5.8
    fringe = np.abs(np.sin(XS * 1.5 + 0.4)) * 1.8
    edge = 1 - np.clip(np.abs(XS - x0) / half, 0, 1) ** 2.4
    mask = (np.abs(XS - x0) <= half) & (YS >= top + 1 - edge * 2) & (YS <= top + 1.6 + fringe + edge)
    over(c, paint(mask, 0.74 - (XS - x0) / half * 0.28 - (YS - top) * 0.10 + np.where(np.sin(XS * 1.5 + YS * 0.5) > 0.3, 0.16, -0.06), FUR), INK)
    locks = {0: ((-6, 9, 3.4), (5, 11, 3.2)), 1: ((-5, 12, 4), (0, 15, 5), (5, 12, 4)), 2: ((-4, 13, 5), (-1, 9, 3))}[view]
    for at, long, wide in locks:
        x = x0 + at
        over(c, limb([(x, top - 3), (x + (-1 if at < 0 else 1), top + long * 0.5), (x + math.sin(at) * 1.2, top + long)], (wide, wide, 1), CRIMSON, 0.12 if at > 0 else 0), CRIMSON[0])


JEFA = HUMAN | {
    "leg": 14, "torso": 13, "shoulder": 6.2, "hip": 2.6, "stride": 5.2, "arm": 13, "arm_w": (4.6, 3.8, 3.2), "leg_w": (4.4, 3.8, 3.2), "boot": 4.4, "fist": 4,
    "front": [(0, 3.4), (0.14, 6.0), (0.4, 5.8), (0.74, 4.4), (1, 5.2)], "side": [(0, 2.8, 2.2), (0.35, 3.8, 4.0), (0.74, 3.0, 2.8), (1, 3.6, 3.2)],
    "sleeve": 0.95, "weapon": "punal", "heavy": "maza", "head_at": (0, 4, 0, 4), "torso_colors": PLUM, "sleeves": PLUM, "legs": NIGHT, "skin": TAN, "hair": CRIMSON,
    "skirt": {"hem": 6, "top": 5.2, "flare": 3.0, "colors": PLUM}, "detail": boss_detail, "mantle": boss_mantle, "loose": (0.7, 0.9),
    "rest": [dict(shift=1, tilt=-1, feet=[(-5, 0), (5, -1)], W=(140, 52), O=(42, 142), weapon=66), dict(lean=1, feet=[(-4, 0), (4, 0)], W=(116, 24), O=(70, 40), weapon=-10)],
    "face": [
        "....hHHHh....",
        "..hHHjjHHHh..",
        ".hHHjjHHHHHh.",
        ".hHjHHHHhHHh.",
        "hHHHhSSShhHHh",
        "hHHhSSSSSxhHh",
        "hHhkkSSSkkhHh",
        "hHhSeSSSexhHi",
        "hHhSSSsSyxhHi",
        "hHhsSSssyxhHi",
        ".hHsSmmmsxHh.",
        ".hHhsSSSxhHh.",
        "..hi.sxx.ih..",
        ".....xqx.....",
    ],
    "nape": [
        "....hHHHh....",
        "..hHHjjHHHh..",
        ".hHHjjHHHHHh.",
        ".hHjjHHHHHHh.",
        "hHHjHHHHhHHHh",
        "hHHHHhHHHhHHh",
        "hHhHHhHHHhHhh",
        "hHhHHHhHHhHhi",
        "hHHhHHhHhHHhi",
        "hhHhHHhHhHhhi",
        ".hHhhHHhhHhi.",
        ".hhHhhHhHhhi.",
        "..hhihHhihi..",
        "...i.ihi.i...",
    ],
    "profile": [
        "....hHHHh.....",
        "..hHHjjHHHh...",
        ".hHHjjHHHHHh..",
        ".hHjjHHHHHhSs.",
        "hHHjHHHHhSSSS.",
        "hHHHHhHhxSSkk.",
        "hHhHHhHhxSSeS.",
        "hHhHHHhixSSSSS",
        "hHHhHHhixsSSS.",
        "hhHhHHhhxsSmm.",
        ".hHhhHHhixsSs.",
        ".hhHhhHhhxsx..",
        "..hhihHh.xqx..",
        "...i.ihi......",
    ],
}


# --- Raíces con hambre ---------------------------------------------------------

LIVE = (206, 170, 118)


def moss(c, seed, amount):
    """Musgo y tierra en las partes altas de la madera."""
    r = np.random.default_rng(seed)
    solid = c.a[:, :, 3] > 0
    top = solid & ~np.roll(solid, 1, axis=0)
    for y, x in zip(*np.where(top)):
        if r.random() < amount:
            for k in range(int(r.integers(1, 3))):
                if c.filled(x, y + k):
                    c.px(x, y + k, LEAF[4 if k == 0 else 3])


def maw(c, x, y, rx, ry, embers, seed=0):
    """Una grieta vertical en la madera, con espinas a los lados y brasas dentro."""
    hole = (np.abs(XS - x + np.sin(YS * 0.5 + seed) * 0.8) <= rx * np.sqrt(np.clip(1 - ((YS - y) / ry) ** 2, 0, 1))) & (np.abs(YS - y) < ry)
    rim = grow(hole) & ~hole & (c.a[:, :, 3] > 0)
    c.a[hole] = (*INK, 255)
    c.a[rim & (XS < x)] = (*ROOT[3], 255); c.a[rim & (XS >= x)] = (*ROOT[1], 255)
    for n, k in enumerate(range(-int(ry) + 2, int(ry) - 1, 2)):  # espinas alternas
        half = rx * math.sqrt(max(0, 1 - (k / ry) ** 2))
        s_ = -1 if n % 2 else 1
        for j in range(max(1, round(half * 0.55))):
            c.px(round(x + s_ * (half - j - 0.5)), round(y + k), APRON[1 if j else 0])
    for ex, ey, size in embers:
        c.rect(x + ex, y + ey, size, size, FIRE[1]); c.px(x + ex, y + ey, FIRE[2])


def finish(c, seed, amount):
    moss(c, seed, amount)
    solid = c.a[:, :, 3] > 0
    rim = solid & ~np.roll(np.roll(solid, 1, axis=0), 1, axis=1) & (c.a[:, :, :3].sum(axis=2) > 150) & (c.a[:, :, 1] <= c.a[:, :, 0])
    c.a[rim] = (*LIVE, 255)  # filo claro arriba a la izquierda: las separa del fondo
    c.a[grow(solid) & ~solid] = (*INK, 255)
    return c


def raigon(view, anim="quieto", i=0, blink=False):
    """Un bulto de raíces encorvado: hombros enormes, brazos hasta el suelo y una grieta donde iría la cabeza."""
    c = Canvas(SIZE, SIZE)
    phase = math.tau * i / WALK if anim == "andar" else None
    x, y = CX, FLOOR
    side, back = view == 2, view == 1
    if anim == "muerto":  # se deshace en un montón de leña
        d = 1 if i == 0 else -1
        for a, b, h, w in ((-26, 20, 3, 6), (-20, 27, 6, 7), (-14, 14, 10, 8), (-22, 4, 8, 5), (-4, 24, 11, 5), (-10, 8, 14, 5)):
            over(c, limb([(x + d * a, y - h + 2), (x + d * (a + b) / 2, y - h - 2), (x + d * b, y - h + 3)], (w * 0.5, w, w * 0.4), ROOT, 0.12), ROOT[0])
        for a, b, h in ((-28, -20, 12), (18, 30, 9), (-6, 2, 20)):
            over(c, limb([(x + d * a, y - h), (x + d * b, y - h + 8)], (1.2, 3.4), ROOT), ROOT[0])
        maw(c, x + d * 4, y - 9, 2.4, 5, ())
        return finish(c, 5, 0.25)
    lean = {"atacar": (-3, -6, 7, 8, 3)[i % 5], "herido": (-6, -2)[i % 2], "caer": (-7, 2, 8)[i % 3], "esquivar": (-5, -2)[i % 2]}.get(anim, 0)
    low = {"atacar": (0, -2, 7, 8, 3)[i % 5], "herido": (1, 4)[i % 2], "caer": (2, 13, 22)[i % 3], "esquivar": 2}.get(anim, 0) + (1 if anim == "quieto" and i == 1 else 0)
    if phase is not None:
        lean, low = 1.5 * math.sin(phase), round(abs(math.sin(phase)) * 2)
    dx, slim = lean * (1 if side else 0.35), 0.72 if side else 1.0

    def at(px_, up):  # un punto del cuerpo: se inclina más cuanto más alto
        return (x + px_ * slim + dx * up / 40 + (up * 0.10 if side else 0), y - up + low * min(1, up / 30))

    for n, (s_, long, up, far) in enumerate(((-1, 22, 5, 1), (1, 21, 5, 1), (-0.8, 17, -1, 0), (0.9, 18, -1, 0), (-0.25, 9, -3, 0), (0.35, 10, -3, 0))):
        lift = 4 * max(0, math.sin(phase + n * 2.1)) if phase is not None else 0
        swing = 2.5 * math.cos(phase + n * 2.1) if phase is not None else 0
        tip = (x + s_ * long * slim + swing, y - up - lift)
        over(c, limb([at(s_ * 3, 13), (x + s_ * long * 0.55, y - 9 - up * 0.6 - lift), tip], (6, 4.4, 1.4), ROOT, 0.2 * far), ROOT[0])

    def arm(s_, near):
        dark = 0.0 if near else 0.24
        sway = 2.5 * math.sin(phase + (0 if near else math.pi)) if phase is not None else 0
        start = at(s_ * 14, 37) if not side else at(-4 if near else 8, 36)
        elbow, hand = (start[0] + s_ * 9, start[1] + 15), (start[0] + s_ * 5 + sway, y - 4 - max(0, sway))
        if side:
            elbow, hand = (start[0] - (3 if near else -5), start[1] + 17), (start[0] + (5 if near else 13) + sway, y - 3 - max(0, sway))
        if anim == "atacar" and near:
            if side:
                elbow, hand = [((start[0] - 12, start[1] - 9), (start[0] - 6, start[1] - 26)), ((start[0] - 15, start[1] - 10), (start[0] - 18, start[1] - 27)), ((start[0] + 17, start[1] + 6), (start[0] + 31, y - 2)),
                               ((start[0] + 16, start[1] + 9), (start[0] + 30, y)), ((start[0] + 9, start[1] + 14), (start[0] + 20, y - 4))][i]
            else:
                front = [((start[0] + s_ * 10, start[1] - 9), (start[0] + s_ * 9, start[1] - 26)), ((start[0] + s_ * 9, start[1] - 12), (start[0] + s_ * 3, start[1] - 29)), ((start[0] + s_ * 9, start[1] + 14), (start[0] - s_ * 5, y + 9)),
                         ((start[0] + s_ * 9, start[1] + 16), (start[0] - s_ * 4, y + 10)), ((start[0] + s_ * 10, start[1] + 14), (start[0] + s_ * 3, y))]
                if back:
                    front[2] = front[3] = ((start[0] + s_ * 8, start[1] - 10), (start[0] - s_ * 4, start[1] - 22))
                elbow, hand = front[i]
        elif anim == "herido":
            elbow, hand = (elbow[0] + s_ * 3, elbow[1] - 8), (hand[0] + s_ * 7, hand[1] - 18)
        heading = math.degrees(math.atan2(hand[1] - elbow[1], hand[0] - elbow[0]))
        for turn in (-62, -22, 20, 58):  # dedos de raíz, abiertos
            mid_ = polar(hand, heading + turn, 5)
            over(c, limb([hand, mid_, polar(mid_, heading + turn * 0.4, 6)], (3.0, 2.2, 0.9), ROOT, dark), ROOT[0])
        over(c, limb([start, elbow, hand], (9, 7.5, 5), ROOT, dark), ROOT[0])
        over(c, limb([(start[0], start[1] + 1), ((start[0] + elbow[0]) / 2 + 2, (start[1] + elbow[1]) / 2), elbow, ((elbow[0] + hand[0]) / 2 - 2, (elbow[1] + hand[1]) / 2)], (2.6, 2.4, 2.4, 1), ROOT, dark - 0.18), ROOT[0])

    def antler(points, widths, dark=0.0):
        over(c, limb([at(*p) for p in points], widths, ROOT, dark), ROOT[0])

    if side:
        arm(1, False)
    elif back:
        arm(1, False); arm(-1, True)
    antler([(-6, 44), (-12, 56), (-20, 62)], (5, 3.6, 1)); antler([(-12, 56), (-9, 66)], (3, 1)); antler([(-17, 60), (-22, 56)], (2, 0.8))
    antler([(7, 44), (11, 53), (9, 59)], (4.6, 3.4, 2.4), 0.15); antler([(11, 53), (19, 57), (21, 63)], (2.8, 2, 0.8), 0.15)
    over(c, limb([at(0, 12), at(0, 26), at(0, 38)], (13, 17, 24), ROOT, 0.34), ROOT[0])  # el fondo, en sombra
    for pts, widths, dark in (([(6, 8), (3, 20), (13, 34), (6, 46)], (6, 7, 9, 5), 0.2), ([(-6, 8), (-3, 20), (-13, 34), (-6, 46)], (6, 7, 9, 5), 0.0),
                              ([(7, 9), (-5, 20), (6, 33), (-3, 46)], (5, 5, 5, 4), 0.1), ([(-7, 9), (5, 20), (-7, 33), (3, 47)], (5, 5.4, 5, 4), -0.05),
                              ([(-17, 36), (-10, 43), (0, 45)], (8, 9, 5), -0.05), ([(17, 36), (10, 43), (1, 45)], (8, 9, 5), 0.18)):
        over(c, limb([at(*p) for p in pts], widths, ROOT, dark), ROOT[0])
    if not back:
        gape = 2.5 if anim == "atacar" and i in (1, 2) else 0
        hx, hy = at(0, 34)
        lit = () if blink or anim == "caer" and i else ((-2, -3, 2), (1, 2, 1)) if not side else ((0, -3, 2),)
        maw(c, round(hx) + (7 if side else 0), round(hy), 3.6 + gape * 0.6, 8 + gape, lit)
    if side:
        arm(1, True)
    elif not back:
        arm(1, False); arm(-1, True)
    for k, up, long in ((-10, 30, 6), (-4, 22, 8), (6, 24, 6), (11, 31, 7)):  # raicillas que cuelgan
        for j in range(long):
            hang = at(k + math.sin(j * 0.7 + k) * 0.9, up - j)
            if c.filled(round(hang[0]), round(hang[1])):
                c.px(round(hang[0]), round(hang[1]), ROOT[0 if j % 3 else 3])
    return finish(c, 3, 0.30)


def raicilla(view, anim="quieto", i=0, blink=False):
    """Un nudo que corre sobre seis raíces, como una araña, y se abre por la mitad para morder."""
    c = Canvas(SIZE, SIZE)
    phase = math.tau * i / WALK if anim == "andar" else None
    x, y = CX, FLOOR
    side, back = view == 2, view == 1
    if anim == "muerto":  # patas arriba, encogidas
        d = 1 if i == 0 else -1
        for k, (a, up) in enumerate(((-11, 13), (-6, 17), (1, 18), (7, 15), (12, 11))):
            over(c, limb([(x + a * 0.4, y - 6), (x + d * a, y - up + 4), (x + d * (a * 0.5 + 2), y - up)], (3, 2.2, 0.9), ROOT, 0.2 * (k % 2)), ROOT[0])
        over(c, limb([(x - 5, y - 4), (x + 5, y - 4)], (9, 10), ROOT, 0.1), ROOT[0])
        maw(c, x + d, y - 4, 1.6, 4, ())
        return finish(c, 8, 0.28)
    jump = (0, 0, -10, -5, 0)[i % 5] if anim == "atacar" else 0
    dash = {"atacar": (-3, -6, 11, 10, 3)[i % 5], "herido": (-5, -2)[i % 2], "esquivar": (-7, -2)[i % 2]}.get(anim, 0)
    low = {"atacar": (2, 4, 0, 1, 1)[i % 5], "herido": (-1, 3)[i % 2], "caer": (-3, 4, 6)[i % 3]}.get(anim, 0) + (1 if anim == "quieto" and i == 1 else 0)
    if phase is not None:
        low = -round(abs(math.sin(phase)) * 1.6)
    bx, by = x + (dash if side else 0), y - 11 + low + jump + (0 if side else dash * (-0.5 if back else 0.5))
    # patas: rodilla alta y punta lejos; las de atrás, más oscuras
    for n, (s_, wide, high, up, far) in enumerate(((-1, 13, 9, 5, 1), (1, 13, 9, 5, 1), (-1, 18, 7, 2, 1), (1, 18, 7, 2, 1), (-1, 15, 4, -2, 0), (1, 15, 4, -2, 0))):
        swing = phase + n * 2.4 if phase is not None else 0
        lift = (4 * max(0, math.sin(swing)) if phase is not None else 0) - jump * (0.4 if n % 2 else 0.8)
        reach_ = 3 * math.cos(swing) if phase is not None else 0
        knee_ = (bx + s_ * wide * 0.62, by - high + low * -0.6)
        over(c, limb([(bx + s_ * 4, by), knee_, (x + dash * 0.4 * side + s_ * wide + reach_, y - up - lift)], (3.8, 3.2, 1.0), ROOT, 0.24 * far), ROOT[0])
    over(c, limb([(bx - 5, by + 1), (bx, by - 1), (bx + 5, by + 1)], (9, 13, 9), ROOT), ROOT[0])
    over(c, limb([(bx - 7, by + 3), (bx - 1, by - 4), (bx + 6, by - 5)], (2, 4, 2), ROOT, -0.12), ROOT[0]); over(c, limb([(bx - 5, by - 5), (bx + 2, by), (bx + 7, by + 4)], (1.6, 3.2, 2), ROOT, 0.12), ROOT[0])
    for k, (a, long) in enumerate(((-150, 9), (-122, 11), (-88, 7), (-52, 9)) if not side else ((-172, 9), (-152, 12), (-130, 10), (-104, 6))):  # espinas del lomo
        base = polar((bx, by - 3), a, 4)
        bend = polar(base, a, long * 0.55)
        over(c, limb([base, bend, polar(bend, a + (14 if k % 2 else -14), long * 0.5)], (3, 2, 0.8), ROOT, 0.1 * (k % 2)), ROOT[0])
    if not back:
        gape = 2.6 if anim == "atacar" and i in (1, 2) else 0
        lit = () if blink or anim == "caer" and i else ((-1, -3, 3),)
        maw(c, round(bx) + (4 if side else 0), round(by), 3.4 + gape, 6.4 + gape * 0.5, lit, 1)
    return finish(c, 8, 0.28)


CAST = {"jimena": JIMENA, "orco": ORCO | {"anims": HERO}, "enano": ENANO | {"anims": HERO}, "tome": TOME, "soldado": SOLDADO, "bandido": BANDIDO, "orco_gris": ORCO_GRIS, "lobo": LOBO,
        "humano": HUMANO | {"anims": HERO}, "arquero": ARQUERA | {"anims": {"lanzar": 5}}, "jefa": JEFA | {"anims": {"fuerte": 5, "empujar": 4}},
        "raigon": {"draw": raigon, "stride": 5.0}, "raicilla": {"draw": raicilla, "stride": 6.0}}

if __name__ == "__main__":
    with Pool() as pool:
        for done in pool.imap_unordered(sheet, sys.argv[1:] or list(CAST)):
            print(done)
