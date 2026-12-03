"""Biblioteca de cenas. Cada cena recebe o frame, o draw, o tempo t, a spec da cena e o alpha da cena.

Todos os tempos ("at") são absolutos em segundos, no mesmo relógio do áudio.
"""
import math
from PIL import ImageDraw
from .core import *

CX = 540


def _at(s, key, default):
    v = s.get(key)
    return float(v) if v is not None else float(default)


def _redraw(frame):
    return ImageDraw.Draw(frame, "RGBA")


# ---------------------------------------------------------------- headline
def headline(frame, d, t, s, a):
    """kicker?, lines[], strike_at?, pill{text,at}?, label{text,at}?"""
    st = s["start"]
    y = 560
    if s.get("kicker"):
        p = eo(prog(t, st, st + 0.35))
        label(d, CX, y, s["kicker"], p * a, ACC, 34)
        y += 150
    lines = s.get("lines", [])
    la = _at(s, "lines_at", st + 0.1)
    for i, ln in enumerate(lines):
        p = pop(t, la + i * 0.08)
        f = fit(d, ln, "black", 118, 900)
        text(d, (CX, lerp(y + 40, y, p) + i * 130), ln, f, WHITE, p * a)
    if s.get("strike_at") is not None and lines:
        ps = eo(prog(t, float(s["strike_at"]), float(s["strike_at"]) + 0.3))
        if ps > 0:
            f = fit(d, lines[0], "black", 118, 900)
            w = d.textlength(lines[0], font=f)
            yy = y + 5
            d.line([(CX - w / 2, yy), (CX - w / 2 + w * ps, yy)], fill=c(RED, a), width=14)
    yb = y + len(lines) * 130 + 60
    pill = s.get("pill")
    if pill:
        p = pop(t, _at(pill, "at", st + 0.6))
        if p > 0:
            f = fit(d, pill["text"], "black", 92 * lerp(0.6, 1, p), 860)
            bb = d.textbbox((CX, yb), pill["text"], font=f, anchor="mm")
            rrect(d, [bb[0] - 28, bb[1] - 20, bb[2] + 28, bb[3] + 22], 16, fill=c(ACC, p * a))
            text(d, (CX, yb), pill["text"], f, BG, p * a)
        yb += 170
    lab = s.get("label")
    if lab:
        p = eo(prog(t, _at(lab, "at", st + 0.8), _at(lab, "at", st + 0.8) + 0.3))
        label(d, CX, yb, lab["text"], p * a, ACC, 34)
    return d


# ---------------------------------------------------------------- stamp
def stamp_scene(frame, d, t, s, a):
    """text, at?, sub{text,at}?"""
    at = _at(s, "at", s["start"])
    p = pop(t, at, 0.3)
    stamp(frame, s["text"], CX, 820, 120, ACC, p * a, s.get("angle", 6), lerp(1.6, 1, p))
    d = _redraw(frame)
    sub = s.get("sub")
    if sub:
        q = eo(prog(t, _at(sub, "at", at + 0.5), _at(sub, "at", at + 0.5) + 0.3))
        label(d, CX, 1080, sub["text"], q * a, ACC, 34)
    return d


# ---------------------------------------------------------------- list
def list_scene(frame, d, t, s, a):
    """kicker?, title, items[{title, sub?, at}] (até 4)"""
    st = s["start"]
    p = eo(prog(t, st, st + 0.4))
    if s.get("kicker"):
        text(d, (CX, lerp(400, 380, p)), s["kicker"], fit(d, s["kicker"], "bold", 54, 900), GREY, p * a)
    text(d, (CX, lerp(480, 460, p)), s.get("title", ""), fit(d, s.get("title", ""), "black", 100, 900), WHITE, p * a)
    items = s.get("items", [])[:4]
    gap = 215 if len(items) <= 3 else 180
    hh = 175 if len(items) <= 3 else 150
    for i, it in enumerate(items):
        t0 = _at(it, "at", st + 0.5 + i * 0.6)
        q = eo(prog(t, t0, t0 + 0.4))
        if q <= 0:
            continue
        nxt = _at(items[i + 1], "at", 1e9) if i + 1 < len(items) else s["end"]
        active = t0 <= t < nxt
        col = ACC if active else WHITE
        y = 620 + i * gap
        x = lerp(240, 120, q)
        rrect(d, [x, y, x + 840, y + hh], 28, fill=c((20, 22, 30), 0.95 * q * a),
              outline=c(col, (0.9 if active else 0.25) * q * a), width=3)
        cy = y + hh / 2
        d.ellipse([x + 34, cy - 45, x + 124, cy + 45], fill=c(col, q * a))
        text(d, (x + 79, cy), str(i + 1), F("black", 54), BG, q * a)
        has_sub = bool(it.get("sub"))
        text(d, (x + 160, cy - (22 if has_sub else 0)), it["title"], fit(d, it["title"], "black", 50, 640), col, q * a, anchor="lm")
        if has_sub:
            text(d, (x + 160, cy + 32), it["sub"], fit(d, it["sub"], "reg", 32, 640), GREY, q * a, anchor="lm")
    return d


# ---------------------------------------------------------------- compare
def compare(frame, d, t, s, a):
    """kicker?, title?, rows[{name, sub?, value 0..1, at?}], winner (índice), winner_at?, winner_text?, note?"""
    st = s["start"]
    p = eo(prog(t, st, st + 0.4))
    if s.get("kicker"):
        text(d, (CX, 380), s["kicker"], fit(d, s["kicker"], "mono", 34, 900), GREY, p * a)
    if s.get("title"):
        text(d, (CX, 440), s["title"], fit(d, s["title"], "mono", 38, 900), ACC, p * a)
    rows = s.get("rows", [])[:3]
    win = s.get("winner")
    for i, r in enumerate(rows):
        t0 = _at(r, "at", st + 0.5 + i * 0.3)
        q = eo(prog(t, t0, t0 + 0.35))
        if q <= 0:
            continue
        col = ACC if i == win else WHITE
        y = 600 + i * 280
        text(d, (130, y), r["name"], fit(d, r["name"], "black", 56, 820), col, q * a, anchor="lm")
        if r.get("sub"):
            text(d, (130, y + 58), r["sub"], fit(d, r["sub"], "reg", 32, 820), GREY, q * a, anchor="lm")
        rrect(d, [130, y + 110, 950, y + 170], 30, fill=c(WHITE, 0.08 * q * a))
        g = eo(prog(t, t0 + 0.3, t0 + 1.4)) * clamp(float(r.get("value", 0.5)))
        if g > 0.02:
            rrect(d, [130, y + 110, 130 + 820 * g, y + 170], 30, fill=c(col, (0.55 if col == WHITE else 1) * q * a))
    if win is not None and win < len(rows):
        pw = pop(t, _at(s, "winner_at", st + 2.2), 0.35)
        if pw > 0:
            stamp(frame, s.get("winner_text", "VENCEU"), 820, 600 + win * 280 - 30, 54, ACC, pw * a, -8, lerp(1.5, 1, pw))
            d = _redraw(frame)
    if s.get("note"):
        text(d, (CX, 1330), s["note"], F("reg", 26), GREY, p * a * 0.8)
    return d


# ---------------------------------------------------------------- chat
def _bubble(d, x, y, w, txt, mine, a, f):
    h = 96
    if mine:
        rrect(d, [x - w, y, x, y + h], 30, fill=c((38, 92, 66), a))
        text(d, (x - w + 30, y + h / 2), txt, f, WHITE, a, anchor="lm")
    else:
        rrect(d, [x, y, x + w, y + h], 30, fill=c((34, 38, 40), a))
        text(d, (x + 30, y + h / 2), txt, f, WHITE, a, anchor="lm")


def chat(frame, d, t, s, a):
    """clock?, clock_sub?, contact, messages[{text, from: me|them, at}], typing[t0,t1]?, badge{text,at}?"""
    st = s["start"]
    p = eo(prog(t, st, st + 0.5))
    top = 580
    if s.get("clock"):
        text(d, (CX, lerp(420, 400, p)), s["clock"], F("black", 170), WHITE, p * a)
        if s.get("clock_sub"):
            text(d, (CX, 505), s["clock_sub"], F("mono", 30), GREY, p * a)
    else:
        top = 420
    x0, x1 = 150, 930
    bottom = top + 680
    rrect(d, [x0, top, x1, bottom], 50, fill=c((14, 18, 16), p * a), outline=c(WHITE, 0.15 * p * a), width=2)
    d.ellipse([x0 + 40, top + 35, x0 + 110, top + 105], fill=c(ACC2, p * a))
    text(d, (x0 + 135, top + 58), s.get("contact", "Contato"), F("bold", 36), WHITE, p * a, anchor="lm")
    ty = s.get("typing")
    typing = ty and float(ty[0]) <= t < float(ty[1])
    text(d, (x0 + 135, top + 92), "digitando..." if typing else "online", F("reg", 26), ACC, p * a, anchor="lm")
    d.line([(x0, top + 135), (x1, top + 135)], fill=c(WHITE, 0.08 * p * a), width=2)
    f = F("semi", 36)
    y = top + 180
    for m in s.get("messages", [])[:4]:
        q = pop(t, _at(m, "at", st + 0.5), 0.35)
        mine = m.get("from", "me") == "me"
        if q > 0:
            w = min(700, d.textlength(m["text"], font=f) + 60)
            if mine:
                _bubble(d, x1 - 40, y + (1 - q) * 70, w, m["text"], True, q * a, f)
            else:
                _bubble(d, x0 + 40, y + (1 - q) * 70, w, m["text"], False, q * a, f)
        y += 125
    if typing:
        for k in range(3):
            bb = 0.5 + 0.5 * math.sin(t * 12 - k)
            d.ellipse([x0 + 70 + k * 36, y + 20 - 8 * bb, x0 + 92 + k * 36, y + 42 - 8 * bb], fill=c(GREY, a))
    b = s.get("badge")
    if b:
        q = eo(prog(t, _at(b, "at", st + 1), _at(b, "at", st + 1) + 0.3))
        label(d, CX, bottom - 130, b["text"], q * a, ACC, 34)
    return d


# ---------------------------------------------------------------- flow
NY = [520, 745, 970, 1195]


def flow(frame, d, t, s, a):
    """titles[{text, at}], nodes[{title, sub?, icon?: bolt|ai|db|check|text, at, chips[{text,at}]?}] (até 4), rail_at?, badge{text,at}?"""
    st = s["start"]
    p = eo(prog(t, st, st + 0.35))
    titles = s.get("titles") or [{"text": s.get("title", ""), "at": st}]
    cur = titles[0]["text"]
    for ti in titles:
        if t >= _at(ti, "at", st):
            cur = ti["text"]
    text(d, (CX, 330), cur, fit(d, cur, "black", 70, 900), WHITE, p * a)
    nodes = s.get("nodes", [])[:4]
    if not nodes:
        return d
    n = len(nodes)
    rail_at = _at(s, "rail_at", _at(nodes[0], "at", st) + 1.0)
    rail = eo(prog(t, rail_at, rail_at + 1.0))
    if rail > 0 and n > 1:
        ytop, ybot = NY[0] + 75, NY[0] + 75 + (NY[n - 1] - NY[0]) * rail
        d.line([(CX, ytop), (CX, ybot)], fill=c(ACC, 0.25 * a), width=6)
        if rail >= 1:
            ph = (t * 140) % 50
            y = ytop + ph
            while y < ybot:
                d.line([(CX, y), (CX, min(y + 22, ybot))], fill=c(ACC, 0.8 * a), width=6)
                y += 50
    for i, nd in enumerate(nodes):
        y = NY[i]
        t0 = _at(nd, "at", st + 0.4 + i * 1.5)
        appear = pop(t, t0)
        slot = eo(prog(t, rail_at + i * 0.15, rail_at + 0.4 + i * 0.15))
        if appear <= 0:
            if slot > 0:
                rrect(d, [130, y, 950, y + 150], 30, fill=c(BG, 0.9 * a), outline=c(WHITE, 0.12 * slot * a), width=3)
            continue
        q = appear
        nxt = _at(nodes[i + 1], "at", 1e9) if i + 1 < n else s["end"] + 1
        active = t0 <= t < nxt
        col = ACC if active else WHITE
        sc = lerp(0.9, 1, q)
        w2, h2 = 410 * sc, 75 * sc
        rrect(d, [CX - w2, y + 75 - h2, CX + w2, y + 75 + h2], 30, fill=c(CARD, q * a),
              outline=c(col, (0.95 if active else 0.3) * q * a), width=4 if active else 3)
        ix, iy = 215, y + 75
        d.ellipse([ix - 48, iy - 48, ix + 48, iy + 48], fill=c(col, q * a))
        icon = nd.get("icon", ["bolt", "ai", "db", "check"][i % 4])
        if icon == "bolt":
            bolt(d, ix, iy, 0.9, BG, q * a)
        elif icon == "ai":
            text(d, (ix, iy), "IA", F("black", 40), BG, q * a)
        elif icon == "db":
            for k in range(3):
                rrect(d, [ix - 24, iy - 26 + k * 18, ix + 24, iy - 14 + k * 18], 5, fill=c(BG, q * a))
        elif icon == "check":
            d.line([(ix - 22, iy + 2), (ix - 6, iy + 18), (ix + 24, iy - 16)], fill=c(BG, q * a), width=9)
        else:
            text(d, (ix, iy), str(icon)[:2], F("black", 40), BG, q * a)
        text(d, (295, y + 52), nd["title"], fit(d, nd["title"], "black", 40, 600), col, q * a, anchor="lm")
        chips = nd.get("chips")
        if chips:
            for k, ch in enumerate(chips[:3]):
                cq = pop(t, _at(ch, "at", t0 + 0.5 + k * 0.4), 0.3)
                if cq <= 0:
                    continue
                cx0 = 295 + k * 190
                rrect(d, [cx0, y + 82, cx0 + 170, y + 126], 22, fill=c(ACC, 0.15 * cq * a), outline=c(ACC, cq * a), width=2)
                text(d, (cx0 + 85, y + 104), ch["text"], fit(d, ch["text"], "mono", 28, 150), ACC, cq * a)
        elif nd.get("sub"):
            text(d, (295, y + 104), nd["sub"], fit(d, nd["sub"], "reg", 32, 600), GREY, q * a, anchor="lm")
    # pacote percorrendo o fluxo
    t_first = _at(nodes[0], "at", st)
    if t >= t_first:
        idx = max(i for i, nd in enumerate(nodes) if t >= _at(nd, "at", st + 0.4 + i * 1.5))
        t0 = _at(nodes[idx], "at", st)
        yA = NY[idx - 1] + 75 if idx > 0 else 380
        yB = NY[idx] + 75
        py = lerp(yA, yB, eo(prog(t, t0 - 0.05, t0 + 0.45)))
        glow = 0.5 + 0.5 * math.sin(t * 8)
        d.ellipse([CX + 380 - 22, py - 22, CX + 380 + 22, py + 22], fill=c(ACC, a))
        d.ellipse([CX + 380 - 36, py - 36, CX + 380 + 36, py + 36], outline=c(ACC, 0.4 * glow * a), width=4)
    b = s.get("badge")
    if b:
        q = eo(prog(t, _at(b, "at", s["end"] - 1.5), _at(b, "at", s["end"] - 1.5) + 0.3))
        label(d, CX, 1365, b["text"], q * a, ACC, 40)
    return d


# ---------------------------------------------------------------- target
def target_scene(frame, d, t, s, a):
    """text, at?, label{text,at}?"""
    at = _at(s, "at", s["start"])
    p = eo(prog(t, at, at + 0.7))
    r = lerp(380, 210, p)
    target(d, CX, 760, r, p * a, ACC, 7)
    spin = (t - at) * 25
    for k in range(12):
        ang = math.radians(spin + k * 30)
        d.line([(CX + math.cos(ang) * (r + 40), 760 + math.sin(ang) * (r + 40)),
                (CX + math.cos(ang) * (r + 62), 760 + math.sin(ang) * (r + 62))], fill=c(ACC, 0.5 * p * a), width=4)
    q = pop(t, at + 0.4)
    if q > 0:
        text(d, (CX, 760), s["text"], fit(d, s["text"], "black", 120 * lerp(0.7, 1, q), 380), WHITE, q * a)
    lab = s.get("label")
    if lab:
        q2 = eo(prog(t, _at(lab, "at", at + 1.2), _at(lab, "at", at + 1.2) + 0.4))
        label(d, CX, 1110, lab["text"], q2 * a, ACC, 40)
    return d


# ---------------------------------------------------------------- handoff
def handoff(frame, d, t, s, a):
    """kicker?, title?, message{text, at}?, handoff_at, left_label?, left_after?, right_label?, badge{text,at}?"""
    st = s["start"]
    p = eo(prog(t, st, st + 0.4))
    if s.get("kicker"):
        text(d, (CX, 330), s["kicker"], fit(d, s["kicker"], "bold", 50, 900), GREY, p * a)
    if s.get("title"):
        text(d, (CX, 410), s["title"], fit(d, s["title"], "black", 96, 900), ACC, p * a)
    m = s.get("message")
    if m:
        q = pop(t, _at(m, "at", st + 1), 0.35)
        if q > 0:
            f = F("semi", 36)
            w = min(700, d.textlength(m["text"], font=f) + 60)
            _bubble(d, 900, 520, w, m["text"], True, q * a, f)
            d.ellipse([900 - w - 75, 535, 900 - w - 15, 595], fill=c(RED, q * a))
            text(d, (900 - w - 45, 565), "!", F("black", 44), WHITE, q * a)
    hat = _at(s, "handoff_at", st + 2.5)
    hand = eo(prog(t, hat, hat + 0.8))
    robot(d, 300, 870, 1.0, ACC if hand < 0.5 else GREY, p * a * lerp(1, 0.3, hand), t)
    text(d, (300, 1010), s.get("left_after", "IA PAUSADA") if hand > 0.5 else s.get("left_label", "IA"),
         F("mono", 30), GREY if hand > 0.5 else ACC, p * a)
    hc = ACC if hand > 0.5 else GREY
    person(d, 780, 880, 1.0, hc, p * a * lerp(0.35, 1, hand))
    text(d, (780, 1010), s.get("right_label", "ATENDENTE"), F("mono", 30), hc, p * a)
    if hand > 0:
        xb = lerp(420, 660, hand)
        d.line([(420, 860), (xb, 860)], fill=c(ACC, a), width=8)
        if hand > 0.9:
            d.polygon([(xb + 10, 860), (xb - 18, 842), (xb - 18, 878)], fill=c(ACC, a))
    b = s.get("badge")
    if b:
        q4 = pop(t, _at(b, "at", hat + 1.0))
        label(d, CX, 1160, b["text"], q4 * a, ACC, 34)
    return d


# ---------------------------------------------------------------- counter
def counter(frame, d, t, s, a):
    """from, to, decimals?, prefix?, suffix?, label?, count_from_at?, count_to_at?"""
    st = s["start"]
    p = pop(t, st)
    t0 = _at(s, "count_from_at", st + 0.2)
    t1 = _at(s, "count_to_at", s["end"] - 0.6)
    v = lerp(float(s.get("from", 0)), float(s.get("to", 100)), eo(prog(t, t0, t1)))
    dec = int(s.get("decimals", 0))
    num = f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    txt = f"{s.get('prefix', '')}{num}{s.get('suffix', '')}"
    text(d, (CX, 800), txt, fit(d, txt, "black", 190 * lerp(0.7, 1, p), 940), ACC, p * a)
    if s.get("label"):
        text(d, (CX, 960), s["label"], fit(d, s["label"], "semi", 46, 900), WHITE, p * a)
    return d


# ---------------------------------------------------------------- photo
_IMG = {}


def _load_img(src):
    """src: caminho local ou URL http(s). Cacheia por processo."""
    if src in _IMG:
        return _IMG[src]
    from PIL import Image
    import io, os
    pub = os.environ.get("PUBLIC_URL", "").rstrip("/")
    if pub and str(src).startswith(pub + "/assets/"):
        local = os.path.join(os.environ.get("DATA_DIR", "/data"), "assets", str(src).rsplit("/", 1)[1])
        if os.path.exists(local):
            src_local = local
            im = Image.open(src_local).convert("RGB")
            _IMG[src] = im
            return im
    if str(src).startswith("http"):
        import httpx
        r = httpx.get(src, timeout=60, follow_redirects=True)
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content))
    else:
        im = Image.open(src)
    im = im.convert("RGB")
    _IMG[src] = im
    return im


class _VideoReader:
    """Lê quadros de um vídeo (clipe real do Vinicius) em ordem, via ffmpeg, sem guardar tudo na memória."""

    def __init__(self, path):
        import subprocess, json as _j
        self.path = path
        info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                               "-of", "json", path], capture_output=True, text=True, check=True)
        st = _j.loads(info.stdout)["streams"][0]
        self.w, self.h = int(st["width"]), int(st["height"])
        self.proc = None
        self.pos = -1
        self.last = None

    def _open(self, t0):
        import subprocess
        if self.proc:
            self.proc.kill()
        self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.3f}", "-i", self.path, "-r", "30",
                                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL)
        self.pos = int(round(max(0, t0) * 30)) - 1
        self.last = None

    def frame(self, t):
        from PIL import Image
        n = int(round(max(0, t) * 30))
        if self.proc is None or n < self.pos or n > self.pos + 90:
            self._open(n / 30)
        size = self.w * self.h * 3
        while self.pos < n:
            buf = self.proc.stdout.read(size)
            if len(buf) < size:  # acabou o vídeo: segura o último quadro
                break
            self.last = buf
            self.pos += 1
        if self.last is None:
            return Image.new("RGB", (self.w, self.h), (10, 14, 12))
        return Image.frombytes("RGB", (self.w, self.h), self.last)


_VID = {}


def _load_video(src):
    if src in _VID:
        return _VID[src]
    import os
    pub = os.environ.get("PUBLIC_URL", "").rstrip("/")
    path = src
    if pub and str(src).startswith(pub + "/assets/"):
        local = os.path.join(os.environ.get("DATA_DIR", "/data"), "assets", str(src).rsplit("/", 1)[1])
        if os.path.exists(local):
            path = local
    if str(path).startswith("http"):
        import httpx, tempfile
        r = httpx.get(path, timeout=120, follow_redirects=True)
        r.raise_for_status()
        fd, path = tempfile.mkstemp(suffix=".mp4")
        os.write(fd, r.content)
        os.close(fd)
    _VID[src] = _VideoReader(path)
    return _VID[src]


def _cover(im, w, h, zoom, fx, fy):
    from PIL import Image
    s = max(w / im.width, h / im.height) * zoom
    iw, ih = int(im.width * s) + 1, int(im.height * s) + 1
    im2 = im.resize((iw, ih), Image.BILINEAR)
    x = int((iw - w) * fx)
    y = int((ih - h) * fy)
    return im2.crop((x, y, x + w, y + h))


_GRAD = {}


def _gradient(w, h, strength):
    from PIL import Image
    k = (w, h, strength)
    if k not in _GRAD:
        g = Image.new("L", (1, h), 0)
        for y in range(h):
            bottom = max(0.0, (y - h * 0.38) / (h * 0.62)) ** 1.2 * 0.94 * strength
            top = max(0.0, 1 - y / (h * 0.16)) * 0.6
            g.putpixel((0, y), int(255 * min(1, bottom + top)))
        _GRAD[k] = g.resize((w, h))
    return _GRAD[k]


def photo(frame, d, t, s, a):
    """Foto real em tela cheia (mode=full) ou em card (mode=card), com zoom lento.
    image (url/caminho), focus [fx, fy] 0..1, zoom_from, zoom_to, kicker?, lines[]?, accent_line (índice destacado em verde),
    label{text,at}?, target{x,y,at}? (mira sobre a foto), tint 0..1"""
    from PIL import Image, ImageEnhance
    st, en = s["start"], s["end"]
    try:
        if s.get("video"):
            # clipe real: quadro do vídeo no tempo da cena (+ video_start)
            src = _load_video(s["video"]).frame(float(s.get("video_start", 0)) + max(0.0, t - st))
        else:
            src = _load_img(s["image"])
    except Exception:
        return d
    p = clamp((t - st) / max(0.1, en - st))
    z = lerp(float(s.get("zoom_from", 1.04)), float(s.get("zoom_to", 1.14)), p)
    fx, fy = (s.get("focus") or [0.5, 0.4])[:2]
    mode = s.get("mode", "full")
    if mode == "full":
        img = _cover(src, W, H, z, fx, fy)
        img = ImageEnhance.Color(img).enhance(0.8)
        dark = Image.new("RGB", (W, H), BG)
        img = Image.composite(dark, img, _gradient(W, H, float(s.get("tint", 1))))
        if a < 1:
            img = Image.blend(frame, img, a)
        frame.paste(img, (0, 0))
        d = ImageDraw.Draw(frame, "RGBA")
        # com linhas grandes o bloco sobe pra caber kicker + 2 linhas + label acima da legenda (1480)
        y = 940 if s.get("lines") else 1060
    else:
        cw, chh = 860, 900
        img = _cover(src, cw, chh, z, fx, fy)
        img = ImageEnhance.Color(img).enhance(0.85)
        m = Image.new("L", (cw, chh), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, cw - 1, chh - 1], 40, fill=int(255 * a))
        q = eo(prog(t, st, st + 0.4))
        oy = int(370 + (1 - q) * 60)
        frame.paste(img, (110, oy), m)
        d = ImageDraw.Draw(frame, "RGBA")
        rrect(d, [110, oy, 110 + cw, oy + chh], 40, outline=c(ACC, 0.9 * a), width=4)
        # card: kicker acima do card, label logo abaixo (nada empilhado nem em cima da legenda)
        y = 290
    tg = s.get("target")
    if tg:
        q = eo(prog(t, _at(tg, "at", st + 0.6), _at(tg, "at", st + 0.6) + 0.6))
        if q > 0:
            target(d, tg.get("x", 540), tg.get("y", 640), lerp(260, 110, q), q * a, ACC, 6)
    if s.get("kicker"):
        q = eo(prog(t, st + 0.2, st + 0.5))
        label(d, CX, y, s["kicker"], q * a, ACC, 34)
        y += 120
    acc_i = s.get("accent_line")
    lines = s.get("lines", [])[:2]
    for i, ln in enumerate(lines):
        q = pop(t, _at(s, "lines_at", st + 0.3) + i * 0.15)
        f = fit(d, ln, "black", 110, 920)
        text(d, (CX, lerp(y + 30, y, q) + i * 120), ln, f, ACC if i == acc_i else WHITE, q * a)
    lab = s.get("label")
    if lab:
        q = eo(prog(t, _at(lab, "at", st + 1), _at(lab, "at", st + 1) + 0.3))
        if mode == "card":
            ly = 370 + chh + 75
        elif lines:
            ly = y + len(lines) * 120 + 30  # logo abaixo das linhas, sem sobrepor
        else:
            ly = 1340
        label(d, CX, ly, lab["text"], q * a, ACC, 34)
    return d


# ---------------------------------------------------------------- lista (formato estético)
_SOFT = {}


def _soft(im, blur, grain):
    """Desfoque + grão aplicados uma vez na foto original (cache): tira o "lisinho de IA"."""
    from PIL import Image, ImageFilter
    import random
    if blur <= 0 and grain <= 0:
        return im
    k = (id(im), blur, grain)
    if k not in _SOFT:
        out = im.filter(ImageFilter.GaussianBlur(blur * max(im.size) / 1920)) if blur > 0 else im
        if grain > 0:
            rnd = random.Random(7)
            n = Image.effect_noise(out.size, 64).convert("RGB")
            out = Image.blend(out, n, grain)
        _SOFT[k] = out
    return _SOFT[k]


_DARK = {}


def _dark_overlay(w, h, k):
    """Escurece a foto inteira (k) e mais embaixo, pra texto branco ler em qualquer foto."""
    from PIL import Image
    key = (w, h, k)
    if key not in _DARK:
        g = Image.new("L", (1, h), 0)
        for y in range(h):
            base = k
            top = max(0.0, 1 - y / (h * 0.22)) * 0.35
            bottom = max(0.0, (y - h * 0.45) / (h * 0.55)) ** 1.1 * 0.45
            g.putpixel((0, y), int(255 * min(0.92, base + top + bottom)))
        _DARK[key] = g.resize((w, h))
    return _DARK[key]


def lista(frame, d, t, s, a):
    """Formato "foto estética + gancho + itens aparecendo um por um".
    image, focus[fx,fy], zoom_from, zoom_to, dark 0..1 (escurecer, padrão 0.42),
    kicker?, hook[] (1-3 linhas grandes, aparecem no 1º frame), accent_line (índice da linha verde),
    items[{text, sub?, at}] (até 5; número automático 1, 2, 3...), numbered (padrão true)"""
    from PIL import Image, ImageEnhance
    st, en = s["start"], s["end"]
    try:
        src = _soft(_load_img(s["image"]), float(s.get("blur", 3)), float(s.get("grain", 0.06)))
    except Exception:
        return d
    p = clamp((t - st) / max(0.1, en - st))
    z = lerp(float(s.get("zoom_from", 1.03)), float(s.get("zoom_to", 1.12)), p)
    fx, fy = (s.get("focus") or [0.5, 0.4])[:2]
    img = _cover(src, W, H, z, fx, fy)
    img = ImageEnhance.Color(img).enhance(0.85)
    dark = Image.new("RGB", (W, H), BG)
    img = Image.composite(dark, img, _dark_overlay(W, H, float(s.get("dark", 0.42))))
    if a < 1:
        img = Image.blend(frame, img, a)
    frame.paste(img, (0, 0))
    d = ImageDraw.Draw(frame, "RGBA")

    y = 400
    if s.get("kicker"):
        q = eo(prog(t, st, st + 0.3))
        label(d, CX, y, s["kicker"], q * a, ACC, 34)
        y += 110
    acc_i = s.get("accent_line")
    hook = s.get("hook", [])[:3]
    for i, ln in enumerate(hook):
        q = pop(t, st + 0.05 + i * 0.12, 0.35)
        f = fit(d, ln, "black", 104, 940)
        yy = lerp(y + 26, y, q) + i * 118
        text(d, (CX + 4, yy + 5), ln, f, (0, 0, 0), 0.55 * q * a)  # sombra
        text(d, (CX, yy), ln, f, ACC if i == acc_i else WHITE, q * a)
    y += len(hook) * 118 + 90

    items = s.get("items", [])[:5]
    numbered = s.get("numbered", True)
    step = 165 if len(items) <= 4 else 140
    x0 = 120
    for i, it in enumerate(items):
        at = _at(it, "at", st + 1.5 + i * 2)
        q = eo(prog(t, at, at + 0.35))
        if q <= 0:
            continue
        yy = y + i * step
        dx = (1 - q) * 60
        if numbered:
            nf = F("black", 78)
            num = str(i + 1)
            text(d, (x0 + dx, yy), num, nf, ACC, q * a, anchor="lm")
            tx = x0 + 95
        else:
            tx = x0
        tf = fit(d, it["text"], "black", 58, W - tx - 70)
        sub = it.get("sub")
        ty = yy - 18 if sub else yy
        text(d, (tx + 4 + dx, ty + 4), it["text"], tf, (0, 0, 0), 0.5 * q * a, anchor="lm")
        text(d, (tx + dx, ty), it["text"], tf, WHITE, q * a, anchor="lm")
        if sub:
            sf = fit(d, sub, "semi", 34, W - tx - 70)
            text(d, (tx + dx, yy + 34), sub, sf, (200, 210, 205), q * a, anchor="lm")
    return d


# ---------------------------------------------------------------- humor e fotos com movimento
def _wrap(d, txt, font, maxw):
    out, cur = [], ""
    for w in txt.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def _beat_now(beats, t, st):
    cur, idx = None, -1
    for i, b in enumerate(beats):
        if t >= _at(b, "at", st):
            cur, idx = b, i
    return cur, idx


def meme(frame, d, t, s, a):
    """Meme estilo "tweet": fundo escuro, texto em cima, foto/reação embaixo; a piada vem em batidas.
    beats[{text, image, focus?, at}] (cada batida troca texto + foto, corte seco com leve punch),
    tag? (selo pequeno acima do texto, ex. "POV", "EXPECTATIVA")"""
    from PIL import Image
    st = s["start"]
    beats = s.get("beats", [])
    b, i = _beat_now(beats, t, st)
    if b is None:
        return d
    bt = _at(b, "at", st)
    d.rectangle([0, 0, W, H], fill=c(BG, a))
    y = 330
    tag = b.get("tag") or s.get("tag")
    if tag:
        tf = F("mono", 30)
        bb = d.textbbox((94, y), tag, font=tf, anchor="lm")
        rrect(d, [bb[0] - 14, bb[1] - 12, bb[2] + 14, bb[3] + 12], 10, fill=c(ACC, 0.14 * a), outline=c(ACC, 0.8 * a), width=2)
        text(d, (94, y), tag, tf, ACC, a, anchor="lm")
        y += 80
    f = F("semi", int(s.get("text_size", 58)))
    lines = _wrap(d, b.get("text", ""), f, 920)
    for ln in lines:
        text(d, (80, y), ln, f, WHITE, a, anchor="lm")
        y += int(f.size * 1.28)
    y += 30
    img_h = H - y - 40
    if b.get("image") and img_h > 300:
        try:
            src = _soft(_load_img(b["image"]), float(s.get("blur", 0.6)), float(s.get("grain", 0.05)))
            k = eo(prog(t, bt, bt + 0.22))
            z = lerp(1.10, 1.03, k) + 0.03 * prog(t, bt, bt + 4)
            fx, fy = (b.get("focus") or [0.5, 0.4])[:2]
            im = _cover(src, 1000, img_h, z, fx, fy)
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 28, fill=int(255 * a))
            frame.paste(im, (40, y), m)
            d = ImageDraw.Draw(frame, "RGBA")
        except Exception:
            pass
    return d


def cortes(frame, d, t, s, a):
    """Fotos em cortes rápidos (photo dump) com punch-in, grão e flash curto na troca.
    kicker? (fixo no topo), beats[{image, focus?, text, sub?, at}], blur (0.8), grain (0.07)"""
    from PIL import Image, ImageEnhance
    st = s["start"]
    beats = s.get("beats", [])
    b, i = _beat_now(beats, t, st)
    if b is None:
        return d
    bt = _at(b, "at", st)
    try:
        src = _soft(_load_img(b["image"]), float(s.get("blur", 0.8)), float(s.get("grain", 0.07)))
    except Exception:
        return d
    k = eo(prog(t, bt, bt + 0.25))
    z = lerp(1.16, 1.05, k) + 0.05 * prog(t, bt + 0.25, bt + 3)
    fx, fy = (b.get("focus") or [0.5, 0.4])[:2]
    img = _cover(src, W, H, z, fx, fy)
    img = ImageEnhance.Color(img).enhance(0.88)
    dark = Image.new("RGB", (W, H), BG)
    img = Image.composite(dark, img, _dark_overlay(W, H, float(s.get("dark", 0.28))))
    if a < 1:
        img = Image.blend(frame, img, a)
    frame.paste(img, (0, 0))
    d = ImageDraw.Draw(frame, "RGBA")
    fl = 1 - prog(t, bt, bt + 0.1)
    if fl > 0 and i > 0:
        d.rectangle([0, 0, W, H], fill=(255, 255, 255, int(150 * fl * a)))
    if s.get("kicker"):
        label(d, CX, 400, s["kicker"], a, ACC, 32)
    q = pop(t, bt + 0.12, 0.3)
    tf = fit(d, b.get("text", ""), "black", 92, 960)
    text(d, (CX + 4, 1230 + 5), b.get("text", ""), tf, (0, 0, 0), 0.5 * q * a)
    text(d, (CX, lerp(1260, 1230, q)), b.get("text", ""), tf, ACC if b.get("accent") else WHITE, q * a)
    if b.get("sub"):
        q2 = eo(prog(t, bt + 0.3, bt + 0.6))
        sf = fit(d, b["sub"], "semi", 44, 940)
        text(d, (CX, 1340), b["sub"], sf, (225, 232, 228), q2 * a)
    return d


SCENES = {
    "meme": meme,
    "cortes": cortes,
    "lista": lista,
    "headline": headline,
    "stamp": stamp_scene,
    "list": list_scene,
    "compare": compare,
    "chat": chat,
    "flow": flow,
    "target": target_scene,
    "handoff": handoff,
    "counter": counter,
    "photo": photo,
}
