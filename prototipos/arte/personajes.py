"""Personajes articulados: un cuerpo por medidas, una pose por fotograma, y encima cabeza, ropa y arma.

Uso: python personajes.py [nombre...]
Cada hoja tiene 3 filas (frente, espaldas, perfil derecho) y 19 columnas:
0-1 quieto, 2 parpadeo, 3-8 andar, 9-13 atacar, 14-15 herido, 16 de rodillas, 17-18 muerto (boca arriba y boca abajo).

Ángulos en grados sobre la pantalla: 0 derecha, 90 abajo, 180 izquierda, -90 arriba.
"W" es el brazo del arma (el derecho del personaje) y "O" el otro. Las poses de espaldas son las de frente en espejo.
"""
import math
import sys
import numpy as np
from generar import Canvas, INK, STONE, WOOD, SKIN, HAIR, APRON, RED, EARTH, ramp

SIZE, CX, FLOOR = 128, 64, 98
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

def weapon(hand, degrees, kind, flip=1):
    """El arma en coordenadas propias: 'along' a lo largo del mango y 'across' hacia el filo."""
    a = math.radians(degrees)
    along = (XS - hand[0]) * math.cos(a) + (YS - hand[1]) * math.sin(a)
    across = (-(XS - hand[0]) * math.sin(a) + (YS - hand[1]) * math.cos(a)) * flip
    layer = Canvas(SIZE, SIZE)

    def put(mask, colors):
        value = colors if isinstance(colors, tuple) else None
        layer.a[mask] = (*value, 255)

    if kind == "espada":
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
    return layer


def slash(c, at, radius, a0, a1, thick):
    """Estela del golpe: sin contorno, fina al nacer y ancha donde va el filo."""
    r = np.hypot(XS - at[0], YS - at[1])
    ang = np.degrees(np.arctan2(YS - at[1], XS - at[0]))
    span = a1 - a0
    f = ((ang - a0) * np.sign(span)) % 360 / abs(span)
    mask = (f <= 1) & (r <= radius) & (r >= radius - thick * f ** 0.8)
    edge = r > radius - 1.3 * f - 0.2
    for part, color in ((mask, (150, 158, 172, 150)), (mask & (f > 0.45), (196, 196, 190, 205)), (mask & edge & (f > 0.2), (244, 236, 212, 255))):
        c.a[part] = color


# --- Poses -----------------------------------------------------------------

def base_pose(spec, view):
    rest = spec["rest"][1 if view == 2 else 0]
    return {"lean": rest.get("lean", 0), "crouch": 0, "shift": rest.get("shift", 0), "head": rest.get("head", (0, 0)), "tilt": rest.get("tilt", 0),
            "feet": list(rest["feet"]), "W": rest["W"], "O": rest["O"], "weapon": rest.get("weapon", 90), "armed": bool(spec.get("weapon"))}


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
    elif anim == "atacar" and side:
        keys = [dict(lean=-2, crouch=1, shift=-1, W=(150, -115), O=(62, 25), weapon=-135, feet=[(-6, 0), (3, 0)]),
                dict(lean=-6, crouch=2, shift=-2, W=(-130, -100), O=(18, -12), weapon=-190, feet=[(-7, 0), (3, -2)], head=(1, 0)),
                dict(lean=7, crouch=4, shift=3, W=(2, 4), O=(152, 118), weapon=2, feet=[(-9, 0), (10, 0)], head=(1, 1)),
                dict(lean=9, crouch=5, shift=3, W=(58, 48), O=(140, 105), weapon=52, feet=[(-9, 0), (10, 0)], head=(1, 2)),
                dict(lean=4, crouch=2, shift=1, W=(88, 45), O=(105, 70), weapon=20, feet=[(-6, 0), (6, 0)])]
        p.update(keys[i])
        k = min(1, leg / 14)
        p["feet"], p["crouch"], p["lean"] = [(a * k, b) for a, b in p["feet"]], round(p["crouch"] * k), round(p["lean"] * (0.4 + 0.6 * k))
    elif anim == "atacar":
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
        p.update(dict(lean=5, crouch=leg - 4, W=(88, 84), O=(80, 70), feet=[(-8, 0), (-3, 0)], head=(2, 4), armed=False) if side else
                 dict(crouch=leg - 4, W=(100, 86), O=(80, 94), head=(1, 4), armed=False))
    elif anim == "muerto":
        p.update([dict(lean=-2, W=(-118, -84), O=(62, 118), feet=[(-1, 0), (6, -2)], head=(-1, 0), armed=False),
                  dict(lean=2, W=(-62, -100), O=(118, 80), feet=[(-3, 0), (1, 0)], head=(1, 1), armed=False)][i])
    return p


# --- Dibujo ----------------------------------------------------------------

def draw(spec, view, anim="quieto", i=0, blink=False):
    p = pose(spec, view, anim, i)
    side, back = view == 2, view == 1
    mirror = -1 if back else 1
    c = Canvas(SIZE, SIZE)
    bob, breath, phase = p.get("bob", 0), p.get("breath", 0), p.get("phase")
    hip_y = FLOOR - spec["leg"] - bob + p["crouch"]
    top = hip_y - spec["torso"] + breath
    hip_x = CX + p["shift"] * mirror
    lean = p["lean"] * (1 if side else mirror)

    def mid(y):  # eje del cuerpo a esa altura
        return hip_x + lean * min(1.0, max(0.0, (hip_y - y) / spec["torso"]))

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
            over(c, weapon(hand, angle, spec["weapon"], 1 if side else spec.get("edge", 1) * (-1 if back else 1)), INK)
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
    behind = back and anim == "atacar" and i in (2, 3)
    hidden = spec.get("hide_back", ()) if back and anim in ("quieto", "andar") else ("W",) if behind else ()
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
            over(c, weapon((CX + (-14 if i else 6), FLOOR + 3), -6 if i else 9, spec["weapon"], 1), INK)
    solid = c.a[:, :, 3] > 0
    c.a[grow(solid) & ~solid] = (*INK, 255)
    if anim == "atacar" and i == 2 and spec.get("weapon") in REACH:
        r = spec["arm"] + REACH[spec["weapon"]]
        if side:
            slash(c, (mid(top + 3), top + 4), r, -112, 2, 5)
        elif back:
            slash(c, (mid(top + 3), top + 4), r - 2, 22, -92, 5)
        else:
            slash(c, (mid(top + 3) + 3, top + 4), r - 1, 196, 88, 5)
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


FRAMES = [("quieto", 0), ("quieto", 1), ("quieto", 0)] + [("andar", i) for i in range(6)] + [("atacar", i) for i in range(5)] + [("herido", 0), ("herido", 1), ("caer", 0), ("muerto", 0), ("muerto", 1)]


def sheet(name, spec):
    out = Canvas(SIZE * len(FRAMES), SIZE * 3)
    for view in range(3):
        for n, (anim, i) in enumerate(FRAMES):
            if "draw" in spec:
                f = spec["draw"](view, anim, i, n == 2)
            else:
                if anim == "atacar" and spec.get("weapon") not in REACH:
                    anim, i = "quieto", 0
                f = draw(spec, 2 if anim == "muerto" else view, anim, i, blink=n == 2)
            out.a[view * SIZE:(view + 1) * SIZE, n * SIZE:(n + 1) * SIZE] = f.a
    out.save(name)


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


LOBO = {"draw": beast}
CAST = {"jimena": JIMENA, "orco": ORCO, "enano": ENANO, "tome": TOME, "soldado": SOLDADO, "bandido": BANDIDO, "orco_gris": ORCO_GRIS, "lobo": LOBO}

if __name__ == "__main__":
    for name in sys.argv[1:] or CAST:
        sheet(name, CAST[name])
