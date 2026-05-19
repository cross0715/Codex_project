import cgi
import json
import mimetypes
import os
import shutil
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


APP_DIR = r"D:\AIGC\AI數字人\heygem-win-50-cache\heygem-win-50"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = os.path.join(BASE_DIR, "compact_ui.html")
UPLOAD_DIR = os.path.join(APP_DIR, "compact_uploads")
RESULT_DIR = os.path.join(APP_DIR, "compact_results")
PORT = int(os.environ.get("HEYGEM_COMPACT_UI_PORT", "7871"))


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def normalize_url(url):
    return url.rstrip("/") + "/"


def candidate_backend_urls():
    urls = ["http://127.0.0.1:7860/", "http://localhost:7860/"]
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = item[4][0]
            if ip.startswith(("127.", "169.254.")):
                continue
            urls.append(f"http://{ip}:7860/")
    except OSError:
        pass

    seen = set()
    for url in urls:
        if url not in seen:
            seen.add(url)
            yield url


def is_heygem_backend(url):
    try:
        with urllib.request.urlopen(normalize_url(url) + "config", timeout=3) as response:
            content = response.read().decode("utf-8", "replace")
        return "process_video" in content and "HeyGem" in content
    except Exception:
        return False


def find_backend():
    env_url = os.environ.get("HEYGEM_BACKEND_URL", "").strip()
    if env_url and is_heygem_backend(env_url):
        return normalize_url(env_url)

    for url in candidate_backend_urls():
        if is_heygem_backend(url):
            return normalize_url(url)
    return None


def safe_name(name):
    name = os.path.basename(name or "upload")
    clean = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
    return clean or "upload"


def safe_join(base, path):
    base_abs = os.path.abspath(base)
    path_abs = os.path.abspath(path)
    if os.path.commonpath([base_abs, path_abs]) != base_abs:
        raise ValueError("Path is outside HeyGem directory")
    return path_abs


def resolve_path(value):
    value = (value or "").strip().strip('"')
    if not value:
        return ""
    if not os.path.isabs(value):
        value = os.path.join(APP_DIR, value)
    return os.path.abspath(value)


def save_upload(form, field_name):
    if field_name not in form:
        return ""

    item = form[field_name]
    if isinstance(item, list):
        item = item[0]

    if not getattr(item, "filename", ""):
        return ""

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"{stamp}_{safe_name(item.filename)}"
    destination = os.path.join(UPLOAD_DIR, filename)
    with open(destination, "wb") as output:
        shutil.copyfileobj(item.file, output)
    return destination


def form_value(form, name, default=""):
    value = form.getfirst(name, default)
    if value is None:
        return default
    return str(value).strip()


def parse_bool(value):
    return str(value).lower() in {"1", "true", "yes", "on"}


def parse_sse(raw):
    current_event = None
    complete_data = None
    error_data = None

    for line in raw.splitlines():
        if line.startswith("event:"):
            current_event = line.split(":", 1)[1].strip()
        elif line.startswith("data:"):
            payload = line.split(":", 1)[1].strip()
            if current_event == "complete":
                complete_data = payload
            elif current_event == "error":
                error_data = payload

    if error_data:
        raise RuntimeError(error_data)
    if not complete_data or complete_data == "null":
        raise RuntimeError("HeyGem did not return a completed result")
    return json.loads(complete_data)


def call_heygem(backend, audio_path, video_path, scale, force_resize, batch_size, mode):
    payload = {
        "data": [
            mode,
            audio_path,
            video_path,
            scale,
            force_resize,
            batch_size,
        ]
    }
    request = urllib.request.Request(
        normalize_url(backend) + "gradio_api/call/process_video",
        data=json_bytes(payload),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        started = json.loads(response.read().decode("utf-8"))

    event_id = started.get("event_id")
    if not event_id:
        raise RuntimeError("HeyGem did not return an event id")

    result_url = normalize_url(backend) + f"gradio_api/call/process_video/{event_id}"
    with urllib.request.urlopen(result_url, timeout=3600) as response:
        raw = response.read().decode("utf-8", "replace")

    data = parse_sse(raw)
    status_text = data[1] if len(data) > 1 else ""
    file_data = data[2] if len(data) > 2 and isinstance(data[2], dict) else {}
    result_path = file_data.get("path")

    if not result_path and data and isinstance(data[0], dict):
        video_info = data[0].get("video", {})
        if isinstance(video_info, dict):
            result_path = video_info.get("path")

    if not result_path or not os.path.exists(result_path):
        raise RuntimeError("HeyGem completed, but the output video was not found")

    os.makedirs(RESULT_DIR, exist_ok=True)
    output_name = f"heygem_{time.strftime('%Y%m%d_%H%M%S')}.mp4"
    saved_path = os.path.join(RESULT_DIR, output_name)
    shutil.copy2(result_path, saved_path)

    return {
        "status": status_text,
        "path": saved_path,
        "file_url": "/file?path=" + urllib.parse.quote(saved_path),
        "download_url": "/file?download=1&path=" + urllib.parse.quote(saved_path),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "HeyGemCompactUI/1.0"

    def log_message(self, fmt, *args):
        sys.stdout.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))
        sys.stdout.flush()

    def send_bytes(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_bytes(status, json_bytes(data), "application/json; charset=utf-8")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            with open(HTML_FILE, "rb") as html:
                self.send_bytes(200, html.read(), "text/html; charset=utf-8")
            return

        if parsed.path == "/health":
            self.send_json(200, {"ok": True})
            return

        if parsed.path == "/api/backend":
            backend = find_backend()
            if backend:
                self.send_json(200, {"ok": True, "backend": backend})
            else:
                self.send_json(503, {"ok": False, "error": "HeyGem backend was not found"})
            return

        if parsed.path == "/api/result-location":
            os.makedirs(RESULT_DIR, exist_ok=True)
            self.send_json(
                200,
                {
                    "ok": True,
                    "path": RESULT_DIR,
                    "display": RESULT_DIR,
                },
            )
            return

        if parsed.path == "/file":
            query = urllib.parse.parse_qs(parsed.query)
            target = query.get("path", [""])[0]
            try:
                target = safe_join(APP_DIR, target)
                if not os.path.exists(target):
                    self.send_json(404, {"ok": False, "error": "File not found"})
                    return
            except ValueError:
                self.send_json(403, {"ok": False, "error": "File is outside HeyGem directory"})
                return

            content_type = mimetypes.guess_type(target)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(os.path.getsize(target)))
            if query.get("download", ["0"])[0] == "1":
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="{os.path.basename(target)}"',
                )
            self.end_headers()
            with open(target, "rb") as source:
                shutil.copyfileobj(source, self.wfile)
            return

        self.send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/open-result-location":
            try:
                os.makedirs(RESULT_DIR, exist_ok=True)
                os.startfile(RESULT_DIR)
                self.send_json(200, {"ok": True, "path": RESULT_DIR})
            except Exception as exc:
                self.send_json(500, {"ok": False, "error": str(exc)})
            return

        if parsed.path != "/api/process":
            self.send_json(404, {"ok": False, "error": "Not found"})
            return

        try:
            content_type, _ = cgi.parse_header(self.headers.get("Content-Type", ""))
            if content_type != "multipart/form-data":
                self.send_json(415, {"ok": False, "error": "Expected multipart form data"})
                return

            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": self.headers.get("Content-Type", ""),
                    "CONTENT_LENGTH": self.headers.get("Content-Length", "0"),
                },
            )

            video_path = save_upload(form, "video_file") or resolve_path(form_value(form, "video_path"))
            audio_path = save_upload(form, "audio_file") or resolve_path(form_value(form, "audio_path"))

            if not video_path or not os.path.exists(video_path):
                self.send_json(400, {"ok": False, "error": "Video file was not found"})
                return
            if not audio_path or not os.path.exists(audio_path):
                self.send_json(400, {"ok": False, "error": "Audio file was not found"})
                return

            backend = find_backend()
            if not backend:
                self.send_json(503, {"ok": False, "error": "HeyGem backend was not found"})
                return

            mode = form_value(form, "mode", "使用上传的视频") or "使用上传的视频"
            scale = int(float(form_value(form, "scale", "2") or "2"))
            batch_size = int(float(form_value(form, "batch_size", "4") or "4"))
            force_resize = parse_bool(form_value(form, "force_resize", "false"))

            result = call_heygem(
                backend=backend,
                audio_path=audio_path,
                video_path=video_path,
                scale=scale,
                force_resize=force_resize,
                batch_size=batch_size,
                mode=mode,
            )
            result.update({"ok": True, "backend": backend})
            self.send_json(200, result)
        except Exception as exc:
            self.send_json(500, {"ok": False, "error": str(exc)})


def main():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(RESULT_DIR, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"HeyGem compact UI: http://127.0.0.1:{PORT}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
