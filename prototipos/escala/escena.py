"""Dos escenas animadas con el héroe a la escala C. Uso: python escena.py <carpeta>"""
import os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import cuerpo, gente, lugar, lamina
from cuerpo import FRONT, BACK, SIDE, CX, CY

STEP = 0.04  # segundos por imagen
CYCLE = {"walk": 20.7 * cuerpo.S, "run": 50.0 * cuerpo.S, "charge": 50.0 * cuerpo.S}  # píxeles que avanza cada vuelta de pasos


class Film:
    """Lista de imágenes: cada una, qué postura, si va en espejo, dónde pisa y cómo está la jefa."""
    def __init__(self, x, y):
        self.x, self.y, self.shots = x, y, []

    def add(self, view, pose, mirror=False, foe=0):
        self.shots.append((view, pose, mirror, round(self.x), round(self.y), foe))

    def go(self, gait, view, to, speed, mirror=False, **change):
        frames = getattr(cuerpo, gait)(view)
        gone = 0.0
        while True:
            dx, dy = to[0] - self.x, to[1] - self.y
            left = float(np.hypot(dx, dy))
            if left < 0.5:
                return
            k = min(left, speed * STEP)
            self.x += dx / left * k; self.y += dy / left * k; gone += k
            self.add(view, frames[int(gone / CYCLE[gait] * len(frames)) % len(frames)][0] | change, mirror)

    def play(self, frames, view, mirror=False, foe=()):
        total, t = sum(f[1] for f in frames), 0.0
        while t < total - 1e-6:
            k, left = 0, t
            while left >= frames[k][1] - 1e-9:
                left -= frames[k][1]; k += 1
            self.add(view, frames[k][0], mirror, next((v for a, b, v in foe if a <= t < b), 0))
            t += STEP


def mill():
    f = Film(70, 276)
    f.play([(cuerpo.rest(SIDE), 0.6)], SIDE)
    f.go("charge", SIDE, (306, 289), 240)
    f.play([(cuerpo.rest(SIDE), 0.24)], SIDE)
    for heavy, hit, wait in ((False, 0.25, 0.6), (True, 0.37, 0.7)):
        f.play(cuerpo.strike(SIDE, heavy), SIDE, foe=[(hit, hit + 0.08, 2), (hit + 0.08, hit + 0.34, 1)])
        f.play([(cuerpo.rest(SIDE), wait)], SIDE)
    f.go("charge", SIDE, (110, 282), 240, True)
    for view in (FRONT, BACK):
        f.play([(cuerpo.rest(view), 0.4)], view); f.play(cuerpo.strike(view), view); f.play([(cuerpo.rest(view), 0.4)], view)
    return f.shots


def house():
    sheathed = dict(weapon=None)
    f = Film(-30, 330)
    f.go("run", SIDE, (300, 322), 200)
    f.go("run", BACK, (352, 262), 170)
    f.play([(cuerpo.rest(BACK) | sheathed | dict(W=(104, 84)), 0.9)], BACK)
    f.play([(cuerpo.rest(FRONT) | sheathed | dict(W=(116, 84)), 0.7)], FRONT)
    f.go("walk", FRONT, (330, 300), 38, weapon=None)
    f.go("run", FRONT, (300, 322), 170)
    f.go("run", SIDE, (-30, 330), 200, True)
    return f.shots


FIGURE, LIT, TEMP = {}, {}, tempfile.gettempdir()


def ground(name):
    p = (lugar.mill if name == "molino" else lugar.house)(1.5)
    np.savez(os.path.join(TEMP, f"fondo_{name}.npz"), rgb=p.image(False)[:, :, :3].astype(float), glow=p.glow, boss=gente.boss(1.5 * lamina.SIZE).image())


def shoot(job):
    name, shot = job
    view, pose, mirror, x, y, foe = shot
    back = FIGURE.get(name)
    if back is None:  # el fondo lo deja hecho el proceso principal
        d = np.load(os.path.join(TEMP, f"fondo_{name}.npz"))
        back = FIGURE[name] = (d["rgb"], d["glow"], d["boss"] if name == "molino" else None)
    rgb, glow, boss = back[0].copy(), back[1].copy(), back[2]
    h, w = glow.shape
    yy, xx = np.mgrid[0:h, 0:w]

    def put(a, cx, cy, at, white=0.0):
        s = ((xx - cx - 2) / 15) ** 2 + ((yy - cy) / 5) ** 2 <= 1
        rgb[s] = rgb[s] * 0.55
        x0, y0 = cx - at[0], cy - at[1]
        l, t, r, b = max(0, x0), max(0, y0), min(w, x0 + a.shape[1]), min(h, y0 + a.shape[0])
        if l >= r or t >= b:
            return
        cut = a[t - y0:b - y0, l - x0:r - x0]
        k = cut[:, :, 3:4] / 255.0
        rgb[t:b, l:r] = rgb[t:b, l:r] * (1 - k) + (cut[:, :, :3] * (1 - white) + np.array((255, 236, 214)) * white) * k
        glow[t:b, l:r][cut[:, :, 3] > 0] = False

    a = cuerpo.Body(view, pose).draw()
    if mirror:
        a = a[:, ::-1]
    jobs = [(y, lambda: put(a, x, y, (a.shape[1] - CX if mirror else CX, CY)))]
    if boss is not None:
        sc = 1.5 * lamina.SIZE
        jobs.append((288, lambda: put(boss, 354 + (0, 3, 5)[foe], 288, (round(20 * sc), round(50 * sc)), (0, 0, 0.75)[foe])))
    for _, work in sorted(jobs, key=lambda j: j[0]):
        work()
    if name not in LIT:  # la luz no cambia de una imagen a otra: se saca una vez
        LIT[name] = lamina.light_maps(glow.shape, 1.5, lamina.MILL if name == "molino" else lamina.DUSK)
    gain, add = LIT[name]
    out = rgb * gain + add
    out[glow] = rgb[glow]
    return np.clip(out, 0, 255).astype(np.uint8)


def film(pool, name, shots, dest):
    got = list(pool.map(shoot, [(name, s) for s in shots], chunksize=6))
    # paleta: el fondo una vez y muchas figuras, para que no pierdan sus colores
    near = [g[max(0, s[4] - 90):s[4] + 12, max(0, min(s[3] - 40, 426 - 130)):][:102, :130] for g, s in zip(got[::4], shots[::4])]
    near += [got[0][190:292, 300:426]] * 12
    strip = np.concatenate([got[0][:102]] + [got[0][k:k + 102] for k in (102, 204, 258)] + [n for n in near if n.shape[0] == 102], 1)
    table = Image.fromarray(strip).quantize(255, dither=0)
    ims = [Image.fromarray(g).resize((g.shape[1] * 2, g.shape[0] * 2), 0).quantize(palette=table, dither=0) for g in got]
    ims[0].save(f"{dest}/movimiento_{name}.gif", save_all=True, append_images=ims[1:], duration=int(STEP * 1000), loop=0, disposal=1)
    print(name, len(ims), "imágenes", flush=True)


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    with ProcessPoolExecutor(10) as pool:
        list(pool.map(ground, ("molino", "casa")))
        with ThreadPoolExecutor(2) as both:
            list(both.map(lambda a: film(pool, *a, sys.argv[1]), (("molino", mill()), ("casa", house()))))
