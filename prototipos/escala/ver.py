import sys
from PIL import Image
import gente
S = "C:/Users/Timonlia/AppData/Local/Temp/claude/s/576758248238/scratchpad/escala/"
out = Image.new("RGBA", (1700, 760), (70, 60, 56, 255))
x = 0
for f in (gente.human, gente.boss):
    for s, zoom in ((0.92, 9), (1.38, 9)):
        im = Image.fromarray(f(s).image(), "RGBA"); im = im.crop(im.getbbox()); z = zoom if s > 1 else 9
        im = im.resize((im.width * z, im.height * z), 0); out.paste(im, (x, 750 - im.height), im); x += im.width + 14
out.save(S + "gente.png"); print(x)
