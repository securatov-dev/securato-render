"""Monta os frames (fundo + cenas + cabeçalho + legenda + CTA) e codifica o MP4 com ffmpeg."""
import os, subprocess, json
from PIL import Image, ImageDraw
from .core import *
from .scenes import SCENES

DEFAULT_PROFILE = {
    "handle": os.environ.get("PROFILE_HANDLE", "vinicius.securato"),
    "name": os.environ.get("PROFILE_NAME", "Vinicius Securato"),
    "bio": os.environ.get("PROFILE_BIO", "Tráfego pago · Automação · IA"),
    "avatar": os.environ.get("PROFILE_AVATAR", os.path.join(ASSETS, "avatar.png")),
    "cta_title": os.environ.get("CTA_TITLE", "Segue pra mais"),
}
SENT_END = (".", "!", "?", ":")


# ------------------------------------------------------------------ legenda
def words_from_alignment(al):
    """Aceita o formato do ElevenLabs /with-timestamps: characters + character_start_times_seconds + character_end_times_seconds."""
    chars = al["characters"]
    st = al["character_start_times_seconds"]
    en = al["character_end_times_seconds"]
    words, cur, w0, w1 = [], "", None, None
    for ch, a, b in zip(chars, st, en):
        if ch.isspace():
            if cur:
                words.append((cur, w0, w1))
            cur, w0 = "", None
            continue
        if w0 is None:
            w0 = a
        cur += ch
        w1 = b
    if cur:
        words.append((cur, w0, w1))
    return words


def words_from_segments(segs):
    words = []
    for sg in segs:
        ws = sg["text"].split()
        if not ws:
            continue
        weights = [len(w) + 2 for w in ws]
        tot = sum(weights)
        acc = float(sg["start"])
        dur = float(sg["end"]) - float(sg["start"])
        for w, k in zip(ws, weights):
            dd = dur * k / tot
            words.append((w, acc, acc + dd))
            acc += dd
    return words


def chunk_words(words, maxw=4):
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or w[0].endswith(SENT_END):
            chunks.append(cur)
            cur = []
    if cur:
        if chunks and len(cur) == 1 and not chunks[-1][-1][0].endswith(SENT_END):
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
    return [(ch[0][1], ch[-1][2], ch) for ch in chunks]


def draw_captions(d, t, chunks, keywords, stop_at):
    if t >= stop_at - 0.05:
        return
    for i, (t0, t1, ch) in enumerate(chunks):
        nxt = chunks[i + 1][0] if i + 1 < len(chunks) else t1 + 0.5
        if t0 - 0.05 <= t < min(t1 + 0.35, nxt - 0.05):
            pa = eo(prog(t, t0 - 0.05, t0 + 0.12))
            full = " ".join(w for w, _, _ in ch).upper()
            f = fit(d, full, "black", 64, 860)
            tw = d.textlength(full, font=f)
            x = 540 - tw / 2
            y = 1480 + (1 - pa) * 20
            sp = d.textlength(" ", font=f)
            for w, w0, w1 in ch:
                on = w0 <= t
                key = w.strip(",.:;!?\"'").lower() in keywords
                col = ACC if (on and key) else WHITE
                d.text((x, y), w.upper(), font=f, fill=c(col, pa * (1.0 if on else 0.45)), anchor="lm",
                       stroke_width=7, stroke_fill=(0, 0, 0, int(230 * pa)))
                x += d.textlength(w.upper(), font=f) + sp
            break


# ------------------------------------------------------------------ cabeçalho e CTA
def header_row(frame, d, prof, a, x=80, y=190):
    if a <= 0.01:
        return d
    R = 30
    paste_alpha(frame, avatar(prof["avatar"], 2 * R), (x, y - R), a)
    d = ImageDraw.Draw(frame, "RGBA")
    fu = F("bold", 32)
    text(d, (x + 2 * R + 20, y), prof["handle"], fu, WHITE, a, anchor="lm")
    wu = d.textlength(prof["handle"], font=fu)
    text(d, (x + 2 * R + 20 + wu + 26, y), "Seguir", fu, IGBLUE, a, anchor="lm")
    return d


def cta_card(frame, d, t, T0, prof):
    a = prog(t, T0 - 0.05, T0 + 0.2)
    d.rectangle([0, 0, W, H], fill=(0, 0, 0, int(170 * a)))
    pc = pop(t, T0, 0.45)
    cy = lerp(1100, 960, eo(prog(t, T0, T0 + 0.45)))
    cw, ch = 860, 860
    x0, y0 = 540 - cw / 2, cy - ch / 2
    rrect(d, [x0, y0, x0 + cw, y0 + ch], 48, fill=c((0, 0, 0), pc * a), outline=c(WHITE, 0.12 * pc * a), width=2)
    R = 190
    ax, ay = 540, y0 + 250
    d.ellipse([ax - R - 16, ay - R - 16, ax + R + 16, ay + R + 16], fill=c(ACC, pc * a))
    d.ellipse([ax - R - 7, ay - R - 7, ax + R + 7, ay + R + 7], fill=c((0, 0, 0), pc * a))
    paste_alpha(frame, avatar(prof["avatar"], 2 * R), (ax - R, ay - R), pc * a)
    d = ImageDraw.Draw(frame, "RGBA")
    q = eo(prog(t, T0 + 0.25, T0 + 0.6))
    text(d, (540, y0 + 500), prof["handle"], fit(d, prof["handle"], "bold", 50, 780), WHITE, q * a)
    text(d, (540, y0 + 562), prof["name"], fit(d, prof["name"], "reg", 36, 780), GREY, q * a)
    text(d, (540, y0 + 622), prof["bio"], fit(d, prof["bio"], "semi", 34, 780), WHITE, 0.9 * q * a)
    b = pop(t, T0 + 0.5, 0.35)
    click = T0 + 2.1
    followed = t >= click
    press = 0.94 if click - 0.12 <= t < click + 0.12 else 1
    bw, bh = 720 * press, 96 * press
    by = y0 + 745
    rrect(d, [540 - bw / 2, by - bh / 2, 540 + bw / 2, by + bh / 2], 22,
          fill=c((38, 38, 40) if followed else IGBLUE, b * a))
    text(d, (540, by), "Seguindo" if followed else "Seguir", F("bold", 40), WHITE, b * a)
    if t >= T0 + 1.0:
        m = eo(prog(t, T0 + 1.0, T0 + 1.95))
        hx, hy = lerp(980, 790, m), lerp(by + 330, by + 22, m)
        if followed:
            rr = prog(t, click, click + 0.5)
            d.ellipse([hx - 40 - 60 * rr, hy - 40 - 60 * rr, hx + 40 + 60 * rr, hy + 40 + 60 * rr],
                      outline=c(WHITE, (1 - rr) * a), width=4)
        fade = 1 - prog(t, click + 0.6, click + 1.0)
        if fade > 0:
            d.ellipse([hx - 30, hy - 30, hx + 30, hy + 30], fill=c(WHITE, 0.85 * a * fade))
    k = eo(prog(t, T0 + 0.1, T0 + 0.45))
    text(d, (540, y0 - 90), prof["cta_title"], fit(d, prof["cta_title"], "black", 74, 900), ACC, k * a)
    return d


# ------------------------------------------------------------------ montagem
TIME_KEYS = {"start", "end", "at", "rail_at", "handoff_at", "winner_at", "strike_at", "lines_at",
             "count_from_at", "count_to_at"}


def _norm(w):
    import unicodedata
    w = w.strip(",.:;!?\"'()").lower()
    return w


def build_anchors(words):
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if w[0].endswith((".", "!", "?")):
            sents.append((cur[0][1], cur[-1][2])); cur = []
    if cur:
        sents.append((cur[0][1], cur[-1][2]))
    return sents


def resolve_time(v, words, sents):
    """Aceita número ou âncora: 's3' (início da frase 3, base 0), 'e3' (fim), 's-1' (última),
    'w:gatilho' (1ª ocorrência da palavra), 'w:gatilho#2' (2ª). Todas aceitam deslocamento: 's3+0.4', 'w:leilão-0.2'."""
    import re
    if v is None or isinstance(v, (int, float)):
        return v
    v = str(v).strip()
    m = re.fullmatch(r"([se])(-?\d+)([+-]\d+(?:\.\d+)?)?", v)
    if m:
        i = int(m.group(2))
        st, en = sents[i]
        return (st if m.group(1) == "s" else en) + float(m.group(3) or 0)
    m = re.fullmatch(r"w:(.+?)(?:#(\d+))?([+-]\d+(?:\.\d+)?)?", v)
    if m:
        target, nth = _norm(m.group(1)), int(m.group(2) or 1)
        k = 0
        for w, a, b in words:
            if _norm(w) == target:
                k += 1
                if k == nth:
                    return a + float(m.group(3) or 0)
        raise ValueError(f"palavra não encontrada na narração: {m.group(1)}")
    try:
        return float(v)
    except ValueError:
        raise ValueError(f"tempo inválido: {v}")


def resolve_tree(obj, words, sents, key=None):
    if isinstance(obj, dict):
        return {k: resolve_tree(v, words, sents, k) for k, v in obj.items()}
    if isinstance(obj, list):
        if key == "typing":
            return [resolve_time(x, words, sents) for x in obj]
        return [resolve_tree(x, words, sents) for x in obj]
    if key in TIME_KEYS:
        return resolve_time(obj, words, sents)
    return obj


class Video:
    def __init__(self, spec, duration):
        self.spec = spec
        self.duration = duration
        self.prof = {**DEFAULT_PROFILE, **(spec.get("profile") or {})}
        if spec.get("alignment"):
            words = words_from_alignment(spec["alignment"])
        else:
            words = words_from_segments(spec.get("segments", []))
        # formato "musica": sem narração, sem legenda palavra por palavra
        self.chunks = [] if spec.get("captions") is False else chunk_words(words, int(spec.get("words_per_caption", 4)))
        sents = build_anchors(words)
        spec = {**spec, "scenes": resolve_tree(spec.get("scenes", []), words, sents),
                "cta": resolve_tree(spec.get("cta") or {}, words, sents)}
        self.spec = spec
        self.keywords = {k.lower() for k in spec.get("keywords", [])}
        cta = spec.get("cta", {})
        self.cta_at = float(cta["at"]) if cta.get("at") is not None else max(0.0, duration - 2.8)
        self.cta_on = cta.get("enabled", True)
        self.scenes = []
        for sc in spec.get("scenes", []):
            if sc.get("type") not in SCENES:
                raise ValueError(f"cena desconhecida: {sc.get('type')}")
            sc = dict(sc)
            sc["start"] = float(sc["start"])
            sc["end"] = float(sc.get("end", sc["start"] + 4))
            self.scenes.append(sc)

    def frame(self, t):
        frame = background(t)
        d = ImageDraw.Draw(frame, "RGBA")
        for sc in self.scenes:
            a = scene_alpha(t, sc["start"], sc["end"], 0.25, 0.3)
            if a > 0:
                d = SCENES[sc["type"]](frame, d, t, sc, a) or d
        stop = self.cta_at if self.cta_on else 1e9
        if self.cta_on and t >= self.cta_at - 0.05:
            d = cta_card(frame, d, t, self.cta_at, self.prof)
        d.rectangle([0, 0, int(W * t / self.duration), 8], fill=c(ACC, 0.9))
        ua = 1 - prog(t, stop - 0.05, stop + 0.2)
        d = header_row(frame, d, self.prof, ua)
        draw_captions(d, t, self.chunks, self.keywords, stop)
        return frame


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def detect_segments(audio_path, script=None, noise="-35dB", min_silence=0.25):
    """Fallback sem alignment: corta o áudio nas pausas. Se 'script' for dado, distribui as frases do roteiro nos trechos."""
    import re
    r = subprocess.run(["ffmpeg", "-i", audio_path, "-af", f"silencedetect=noise={noise}:d={min_silence}", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r.stderr)]
    dur = probe_duration(audio_path)
    bounds, cur = [], 0.0
    for s, e in zip(starts, ends):
        if s - cur > 0.15:
            bounds.append((cur, s))
        cur = e
    if dur - cur > 0.15:
        bounds.append((cur, dur))
    if not script:
        return [{"start": a, "end": b, "text": ""} for a, b in bounds]
    phrases = [p.strip() for p in re.split(r"(?<=[.!?:,;])\s+", script.strip()) if p.strip()]
    if len(phrases) == len(bounds):
        return [{"start": a, "end": b, "text": p} for (a, b), p in zip(bounds, phrases)]
    words = script.split()
    total = sum(b - a for a, b in bounds) or 1
    segs, wi = [], 0
    for k, (a, b) in enumerate(bounds):
        n = len(words) - wi if k == len(bounds) - 1 else max(1, round(len(words) * (b - a) / total))
        segs.append({"start": a, "end": b, "text": " ".join(words[wi:wi + n])})
        wi += n
    return segs


def music_auto_start(audio_path, max_frac=0.45):
    """Pula a introdução calma: acha o 1º ponto em que a música chega perto da energia "cheia" dela."""
    import array, math
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio_path, "-ac", "1", "-ar", "4000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = array.array("h")
    a.frombytes(raw[: len(raw) // 2 * 2])
    win = 2000  # 0,5 s
    rms = [math.sqrt(sum(x * x for x in a[i:i + win]) / win) for i in range(0, len(a) - win, win)]
    if len(rms) < 8:
        return 0.0
    ref = sorted(rms)[int(len(rms) * 0.75)]
    lim = int(len(rms) * max_frac)
    for i, r in enumerate(rms[:lim]):
        if r >= 0.7 * ref:
            return max(0.0, i * 0.5 - 0.25)
    return 0.0


def render_video(spec, audio_path, out_path, progress=None, preset="veryfast", crf=18):
    music = spec.get("captions") is False
    duration = float(spec.get("duration") or probe_duration(audio_path))
    if music:
        spec = {**spec, "segments": []}
    elif not spec.get("alignment") and not spec.get("segments"):
        spec = {**spec, "segments": detect_segments(audio_path, spec.get("script"))}
    v = Video(spec, duration)
    tmp = out_path + ".part.mp4"
    af, ss = [], []
    if music:
        st = spec.get("music_start", "auto")
        st = music_auto_start(audio_path) if st == "auto" else float(st or 0)
        if st > 0:
            ss = ["-ss", f"{st:.2f}"]  # música de fundo: entra suave, sai suave e corta no fim do vídeo
        vol = float(spec.get("music_volume", 0.9))
        af = ["-af", f"volume={vol},afade=t=in:d=0.6,afade=t=out:st={max(0, duration - 1.8):.2f}:d=1.8"]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", *ss, "-i", audio_path, "-map", "0:v", "-map", "1:a", *af,
                          "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp],
                         stdin=subprocess.PIPE)
    n = int(duration * FPS)
    try:
        for i in range(n):
            p.stdin.write(v.frame(i / FPS).tobytes())
            if progress and i % 30 == 0:
                progress(i / n)
        p.stdin.close()
    except BrokenPipeError:
        pass
    if p.wait() != 0:
        raise RuntimeError("ffmpeg falhou")
    os.replace(tmp, out_path)
    return out_path


def render_stills(spec, audio_path, times, prefix):
    duration = float(spec.get("duration") or probe_duration(audio_path))
    if not spec.get("alignment") and not spec.get("segments"):
        spec = {**spec, "segments": detect_segments(audio_path, spec.get("script"))}
    v = Video(spec, duration)
    out = []
    for t in times:
        path = f"{prefix}_{t}.jpg"
        v.frame(float(t)).save(path, quality=90)
        out.append(path)
    return out
