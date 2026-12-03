"""Securato Render — API que transforma um JSON de cenas + narração em Reel MP4 (1080x1920).

Fluxo: POST /render -> {id}  |  GET /jobs/{id} -> status  |  GET /files/{id}.mp4 -> vídeo (URL pública p/ o Instagram)
"""
import base64, json, os, queue, threading, time, traceback, uuid
import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from engine.render import render_video, probe_duration

API_KEY = os.environ.get("API_KEY", "")
DATA = os.environ.get("DATA_DIR", "/data")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")
ELEVEN_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
TTS_MODEL = os.environ.get("TTS_MODEL", "eleven_v3")
KEEP_DAYS = float(os.environ.get("KEEP_DAYS", "7"))
os.makedirs(f"{DATA}/jobs", exist_ok=True)
os.makedirs(f"{DATA}/out", exist_ok=True)
os.makedirs(f"{DATA}/audio", exist_ok=True)
os.makedirs(f"{DATA}/assets", exist_ok=True)

app = FastAPI(title="Securato Render", version="1.0")
Q: "queue.Queue[str]" = queue.Queue()
LOCK = threading.Lock()


def _job_path(jid):
    return f"{DATA}/jobs/{jid}.json"


def save_job(job):
    with LOCK:
        tmp = _job_path(job["id"]) + ".tmp"
        with open(tmp, "w") as f:
            json.dump(job, f, ensure_ascii=False)
        os.replace(tmp, _job_path(job["id"]))


def load_job(jid):
    p = _job_path(jid)
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def check_key(key):
    if not API_KEY:
        raise HTTPException(500, "API_KEY não configurada no servidor")
    if key != API_KEY:
        raise HTTPException(401, "API key inválida")


def file_url(request_base, jid):
    base = PUBLIC_URL or request_base.rstrip("/")
    return f"{base}/files/{jid}.mp4"


# ------------------------------------------------------------------ áudio
def fetch_audio(job, spec):
    path = f"{DATA}/audio/{job['id']}.mp3"
    if spec.get("audio_base64"):
        with open(path, "wb") as f:
            f.write(base64.b64decode(spec["audio_base64"]))
    elif spec.get("audio_url"):
        with httpx.Client(timeout=120, follow_redirects=True) as c:
            r = c.get(spec["audio_url"])
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
    elif spec.get("tts"):
        tts = spec["tts"]
        if not ELEVEN_KEY:
            raise RuntimeError("ELEVENLABS_API_KEY não configurada")
        body = {"text": tts["text"], "model_id": tts.get("model_id", TTS_MODEL)}
        if tts.get("voice_settings"):
            body["voice_settings"] = tts["voice_settings"]
        with httpx.Client(timeout=300) as c:
            r = c.post(f"https://api.elevenlabs.io/v1/text-to-speech/{tts['voice_id']}/with-timestamps",
                       headers={"xi-api-key": ELEVEN_KEY}, json=body)
            if r.status_code >= 400:
                raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:300]}")
            data = r.json()
        with open(path, "wb") as f:
            f.write(base64.b64decode(data["audio_base64"]))
        if not spec.get("alignment"):
            spec["alignment"] = data.get("alignment") or data.get("normalized_alignment")
    else:
        raise RuntimeError("informe audio_url, audio_base64 ou tts")
    return path, spec


# ------------------------------------------------------------------ worker
def worker():
    while True:
        jid = Q.get()
        job = load_job(jid)
        if not job:
            continue
        try:
            job.update(status="processing", started_at=time.time())
            save_job(job)
            spec = job["spec"]
            audio, spec = fetch_audio(job, spec)
            job["duration"] = probe_duration(audio)
            out = f"{DATA}/out/{jid}.mp4"

            def prog(p):
                job["progress"] = round(p, 3)
                save_job(job)

            render_video(spec, audio, out, progress=prog)
            job.update(status="done", progress=1.0, finished_at=time.time(), file=out)
            job.pop("spec", None)
            save_job(job)
        except Exception as e:
            job.update(status="error", error=str(e), trace=traceback.format_exc()[-2000:], finished_at=time.time())
            job.pop("spec", None)
            save_job(job)
        cb = job.get("callback_url")
        if cb:
            for tent in range(5):
                try:
                    r = httpx.post(cb, json=public_job(job), timeout=20)
                    if r.status_code < 400:
                        job["callback_ok"] = True
                        break
                except Exception:
                    pass
                time.sleep(5 * (tent + 1))
            save_job(job)
        Q.task_done()


def janitor():
    while True:
        cutoff = time.time() - KEEP_DAYS * 86400
        for sub in ("out", "audio", "jobs"):
            d = f"{DATA}/{sub}"
            for fn in os.listdir(d):
                p = os.path.join(d, fn)
                try:
                    if os.path.getmtime(p) < cutoff:
                        os.remove(p)
                except OSError:
                    pass
        time.sleep(3600)


def public_job(job):
    out = {k: job.get(k) for k in ("id", "status", "progress", "error", "duration", "created_at", "finished_at", "ref")}
    if job.get("status") == "done":
        out["video_url"] = job.get("video_url")
    out["caption"] = job.get("caption")
    return out


@app.on_event("startup")
def _start():
    # retoma jobs que ficaram na fila se o container reiniciou
    for fn in sorted(os.listdir(f"{DATA}/jobs")):
        if fn.endswith(".json"):
            j = load_job(fn[:-5])
            if j and j.get("status") in ("queued", "processing") and j.get("spec"):
                j["status"] = "queued"
                save_job(j)
                Q.put(j["id"])
    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=janitor, daemon=True).start()


# ------------------------------------------------------------------ rotas
@app.get("/health")
def health():
    return {"ok": True, "queue": Q.qsize(), "tts": bool(ELEVEN_KEY)}


@app.post("/render")
async def render(request: Request, x_api_key: str = Header(default="")):
    check_key(x_api_key)
    spec = await request.json()
    if not isinstance(spec, dict) or not spec.get("scenes"):
        raise HTTPException(400, "JSON precisa ter 'scenes'")
    if not (spec.get("audio_url") or spec.get("audio_base64") or spec.get("tts")):
        raise HTTPException(400, "informe audio_url, audio_base64 ou tts")
    # idempotência: mesmo 'ref' não gera vídeo duplicado
    ref = spec.get("ref")
    if ref:
        for fn in os.listdir(f"{DATA}/jobs"):
            j = load_job(fn[:-5]) if fn.endswith(".json") else None
            if j and j.get("ref") == ref and j.get("status") in ("queued", "processing", "done"):
                return JSONResponse(public_job(j) | {"duplicate": True})
    jid = uuid.uuid4().hex
    job = {"id": jid, "status": "queued", "progress": 0, "created_at": time.time(), "ref": ref,
           "callback_url": spec.pop("callback_url", None), "caption": spec.get("caption"),
           "video_url": file_url(str(request.base_url), jid), "spec": spec}
    save_job(job)
    Q.put(jid)
    return public_job(job) | {"status_url": f"{(PUBLIC_URL or str(request.base_url).rstrip('/'))}/jobs/{jid}"}


@app.get("/jobs/{jid}")
def get_job(jid: str, x_api_key: str = Header(default="")):
    check_key(x_api_key)
    j = load_job(jid)
    if not j:
        raise HTTPException(404, "job não encontrado")
    return public_job(j)


@app.post("/assets")
async def save_asset(request: Request, x_api_key: str = Header(default="")):
    """Baixa uma imagem de uma URL (ex.: geração do ElevenLabs, que expira) e guarda com URL permanente."""
    check_key(x_api_key)
    body = await request.json()
    url = body.get("url")
    if not url:
        raise HTTPException(400, "informe url")
    if url.startswith("data:"):
        # upload direto (arquivo mandado pelo Vinicius): data:<mime>;base64,<...>
        head, _, b64 = url.partition(",")
        ctype = head[5:].split(";")[0]
        content = base64.b64decode(b64)
    else:
        with httpx.Client(timeout=120, follow_redirects=True) as c:
            r = c.get(url)
            r.raise_for_status()
        ctype = r.headers.get("content-type", "")
        content = r.content
    base = PUBLIC_URL or str(request.base_url).rstrip("/")
    if body.get("kind") == "video" or ctype.startswith("video/"):
        import subprocess
        aid = uuid.uuid4().hex
        raw = f"{DATA}/assets/{aid}.src"
        with open(raw, "wb") as f:
            f.write(content)
        out = f"{DATA}/assets/{aid}.mp4"
        # normaliza: aplica rotação, h264, 30 fps, sem áudio
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-an", "-r", "30", "-c:v", "libx264", "-crf", "18",
                        "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
        os.remove(raw)
        return {"id": aid, "url": f"{base}/assets/{aid}.mp4", "kind": "video"}
    if body.get("kind") == "audio" or ctype.startswith("audio/"):
        aid = uuid.uuid4().hex
        with open(f"{DATA}/assets/{aid}.mp3", "wb") as f:
            f.write(content)
        return {"id": aid, "url": f"{base}/assets/{aid}.mp3", "kind": "audio"}
    from PIL import Image
    import io
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(content))).convert("RGB")
    if max(im.size) > 2048:
        im.thumbnail((2048, 2048))
    aid = uuid.uuid4().hex
    im.save(f"{DATA}/assets/{aid}.jpg", quality=90)
    return {"id": aid, "url": f"{base}/assets/{aid}.jpg", "width": im.width, "height": im.height}


@app.get("/assets/{name}")
def get_asset(name: str):
    types = {".jpg": "image/jpeg", ".mp3": "audio/mpeg", ".mp4": "video/mp4"}
    ext = name[-4:]
    if ext not in types or "/" in name or ".." in name:
        raise HTTPException(404)
    p = f"{DATA}/assets/{name}"
    if not os.path.exists(p):
        raise HTTPException(404)
    return FileResponse(p, media_type=types[ext])


@app.get("/files/{name}")
def get_file(name: str):
    # público de propósito: a API do Instagram precisa baixar o vídeo. O id é um UUID aleatório.
    if not name.endswith(".mp4") or "/" in name or ".." in name:
        raise HTTPException(404)
    p = f"{DATA}/out/{name}"
    if not os.path.exists(p):
        raise HTTPException(404)
    return FileResponse(p, media_type="video/mp4")
