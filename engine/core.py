"""Primitivas de desenho, paleta e utilitários de tempo do motor Securato Render."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ASSETS = os.environ.get("ASSETS_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets"))

BG = (7, 10, 9)
ACC = (118, 222, 160)      # verde de destaque (derivado da camisa)
ACC2 = (70, 85, 77)        # tom da camisa
WHITE = (245, 245, 247)
GREY = (125, 130, 142)
RED = (255, 77, 94)
IGBLUE = (0, 149, 246)
CARD = (16, 22, 19)

_FONTS = {
    "black": "InterDisplay-Black.otf",
    "bold": "InterDisplay-Bold.otf",
    "semi": "Inter-SemiBold.otf",
    "reg": "Inter-Regular.otf",
    "mono": "DejaVuSansMono-Bold.ttf",
}
_fc = {}


def F(kind, size):
    size = max(8, int(round(size)))
    k = (kind, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(ASSETS, "fonts", _FONTS[kind]), size)
    return _fc[k]


def c(col, a=1.0):
    return (col[0], col[1], col[2], int(255 * max(0.0, min(1.0, a))))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, t0, t1):
    return clamp((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)


def eo(x):
    return 1 - (1 - x) ** 3


def eob(x):
    s = 1.70158
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, x):
    return a + (b - a) * x


def pop(t, at, dur=0.4):
    """Entrada com leve overshoot, devolve 0..1 (já com clamp)."""
    return clamp(eob(prog(t, at, at + dur)))


def scene_alpha(t, t0, t1, fin=0.25, fout=0.25):
    return min(prog(t, t0, t0 + fin), 1 - prog(t, t1 - fout, t1))


def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def text(d, xy, s, font, col, a=1.0, anchor="mm"):
    if a <= 0.004 or not s:
        return
    d.text(xy, s, font=font, fill=c(col, a), anchor=anchor)


def fit(d, s, kind, size, maxw):
    f = F(kind, size)
    w = d.textlength(s, font=f)
    if w > maxw:
        f = F(kind, size * maxw / w)
    return f


def label(d, x, y, s, a, col=ACC, size=32):
    if a <= 0.004:
        return
    f = fit(d, s, "mono", size, 860)
    bb = d.textbbox((x, y), s, font=f, anchor="mm")
    pad = 14
    rrect(d, [bb[0] - pad, bb[1] - pad + 2, bb[2] + pad, bb[3] + pad], 10,
          fill=c(col, 0.14 * a), outline=c(col, 0.8 * a), width=2)
    text(d, (x, y), s, f, col, a)


def stamp(frame, s, cx, cy, size, col, a, ang, scale):
    if a <= 0.004:
        return
    f = F("black", size * scale)
    tmp = Image.new("RGBA", (1200, 500), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((600, 250), s, font=f, anchor="mm")
    if bb[2] - bb[0] > 1000:
        f = F("black", size * scale * 1000 / (bb[2] - bb[0]))
        bb = td.textbbox((600, 250), s, font=f, anchor="mm")
    td.rounded_rectangle([bb[0] - 30, bb[1] - 24, bb[2] + 30, bb[3] + 24], 18, outline=c(col, a), width=int(10 * scale))
    td.text((600, 250), s, font=f, fill=c(col, a), anchor="mm")
    tmp = tmp.rotate(ang, resample=Image.BICUBIC)
    frame.paste(tmp, (int(cx - 600), int(cy - 250)), tmp)


def target(d, cx, cy, r, a, col=ACC, wdt=6):
    if a <= 0.004:
        return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c(col, a), width=wdt)
    d.ellipse([cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35], outline=c(col, a), width=wdt)
    L = r * 0.45
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        d.line([(cx + dx * (r - L * 0.5), cy + dy * (r - L * 0.5)), (cx + dx * (r + L), cy + dy * (r + L))],
               fill=c(col, a), width=wdt)


def person(d, cx, cy, s, col, a):
    d.ellipse([cx - 42 * s, cy - 110 * s, cx + 42 * s, cy - 26 * s], fill=c(col, a))
    rrect(d, [cx - 80 * s, cy - 10 * s, cx + 80 * s, cy + 110 * s], 60 * s, fill=c(col, a))


def robot(d, cx, cy, s, col, a, t):
    d.line([(cx, cy - 120 * s), (cx, cy - 90 * s)], fill=c(col, a), width=int(6 * s))
    d.ellipse([cx - 12 * s, cy - 136 * s, cx + 12 * s, cy - 112 * s], fill=c(col, a))
    rrect(d, [cx - 100 * s, cy - 90 * s, cx + 100 * s, cy + 60 * s], 40 * s, outline=c(col, a), width=int(8 * s))
    blink = 0.15 if (t * 1.3) % 3 < 0.12 else 1
    for ex in (-42, 42):
        d.ellipse([cx + (ex - 16) * s, cy - (30 + 16 * blink) * s, cx + (ex + 16) * s, cy - (30 - 16 * blink) * s],
                  fill=c(col, a))
    rrect(d, [cx - 40 * s, cy + 15 * s, cx + 40 * s, cy + 25 * s], 5 * s, fill=c(col, a))


def bolt(d, cx, cy, s, col, a):
    pts = [(0, -40), (-22, 6), (-4, 6), (-12, 40), (22, -8), (4, -8), (12, -40)]
    d.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=c(col, a))


def make_bg():
    bg = Image.new("RGB", (W, H + 90), BG)
    d = ImageDraw.Draw(bg, "RGBA")
    for x in range(0, W + 1, 90):
        d.line([(x, 0), (x, H + 90)], fill=(255, 255, 255, 9), width=1)
    for y in range(0, H + 91, 90):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 9), width=1)
    glow = Image.new("RGBA", (W, H + 90), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse([-200, 300, 900, 1300], fill=(60, 140, 100, 40))
    g.ellipse([400, 900, 1400, 1800], fill=(118, 222, 160, 14))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow)
    vig = Image.new("L", (W, H + 90), 0)
    ImageDraw.Draw(vig).ellipse([-350, -250, W + 350, H + 340], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(220))
    bg = Image.composite(bg, Image.new("RGBA", (W, H + 90), (0, 0, 0, 255)), vig)
    return bg.convert("RGB")


_BG = None


def background(t):
    global _BG
    if _BG is None:
        _BG = make_bg()
    off = int((t * 14) % 90)
    return _BG.crop((0, off, W, off + H)).copy()


_AV = {}


def avatar(path, size):
    k = (path, size)
    if k not in _AV:
        im = Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
        m = Image.new("L", (size, size), 0)
        ImageDraw.Draw(m).ellipse([0, 0, size - 1, size - 1], fill=255)
        im.putalpha(m)
        _AV[k] = im
    return _AV[k]


def paste_alpha(frame, im, xy, a):
    if a <= 0.004:
        return
    if a < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    frame.paste(im, (int(xy[0]), int(xy[1])), im)
