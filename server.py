#!/usr/bin/env python3
"""
Сервер сайта + личный кабинет. Только стандартная библиотека Python 3.8+.

Запуск:  python3 server.py
Сайт:    http://localhost:8765/
Кабинет: http://localhost:8765/admin.html

Пароль кабинета лежит в config.json (создаётся при первом запуске).
Наружу отдаётся только папка public/; config.json и data/ недоступны из браузера.
"""
import base64
import binascii
import hmac
import json
import os
import secrets
import uuid
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(ROOT, "public")
UPLOADS = os.path.join(PUBLIC, "media", "uploads")
DATA_FILE = os.path.join(ROOT, "data", "profiles.json")
CONFIG_FILE = os.path.join(ROOT, "config.json")
PUBLIC_DATA = os.path.join(PUBLIC, "data.json")

MAX_BODY = 250 * 1024 * 1024  # 250 МБ на один запрос (видео)
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".mp4", ".webm", ".mov"}
SESSIONS = set()


def load_config():
    if not os.path.exists(CONFIG_FILE):
        cfg = {"admin_password": secrets.token_urlsafe(12), "port": 8765}
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        print("Создан config.json — пароль от кабинета внутри него.")
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


CONFIG = load_config()


def read_data():
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def write_data(data):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)  # атомарная запись — файл не побьётся
    publish_copy(data)


def publish_copy(data):
    # копия для GitHub Pages: сайт без сервера читает public/data.json
    tmp = PUBLIC_DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PUBLIC_DATA)
    try:  # папка site/ для любого хостинга — сбой сборки не мешает сохранению
        from build import build_site
        build_site(data)
    except Exception as e:
        print("Не удалось собрать site/:", e)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=PUBLIC, **kw)

    def end_headers(self):
        # html всегда свежий — после правок сайта браузер не покажет старую версию
        if self.path.split("?", 1)[0].endswith((".html", "/")):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    # ---------- помощники ----------
    def send_json(self, obj, status=200, headers=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            raise ValueError("bad size")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def is_authed(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        tok = c.get("session")
        return bool(tok and tok.value in SESSIONS)

    def same_origin(self):
        # защита от CSRF: запись принимаем только со своего сайта
        origin = self.headers.get("Origin")
        return origin is None or origin.split("://", 1)[-1] == self.headers.get("Host")

    # ---------- GET ----------
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/data":
            return self.send_json(read_data())
        if path == "/api/me":
            return self.send_json({"authed": self.is_authed()})
        return super().do_GET()

    # ---------- POST ----------
    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if not self.same_origin():
            return self.send_json({"error": "forbidden"}, 403)
        try:
            if path == "/api/login":
                body = self.read_json()
                if hmac.compare_digest(str(body.get("password", "")).encode(), str(CONFIG["admin_password"]).encode()):
                    tok = secrets.token_urlsafe(32)
                    SESSIONS.add(tok)
                    return self.send_json({"ok": True}, headers={
                        "Set-Cookie": f"session={tok}; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800"})
                return self.send_json({"error": "Неверный пароль"}, 401)

            if path == "/api/logout":
                c = SimpleCookie(self.headers.get("Cookie", ""))
                if c.get("session"):
                    SESSIONS.discard(c["session"].value)
                return self.send_json({"ok": True}, headers={"Set-Cookie": "session=; Path=/; Max-Age=0"})

            if not self.is_authed():
                return self.send_json({"error": "Нужно войти"}, 401)

            if path == "/api/data":
                data = self.read_json()
                if not isinstance(data, dict) or not isinstance(data.get("profiles"), list):
                    return self.send_json({"error": "Неверный формат"}, 400)
                write_data(data)
                return self.send_json({"ok": True})

            if path == "/api/upload":
                body = self.read_json()
                ext = os.path.splitext(str(body.get("name", "")))[1].lower()
                if ext not in ALLOWED_EXT:
                    return self.send_json({"error": "Такой тип файла нельзя"}, 400)
                raw = base64.b64decode(body.get("data", ""), validate=True)
                os.makedirs(UPLOADS, exist_ok=True)
                fname = uuid.uuid4().hex + ext  # имя генерируем сами — никаких ../
                with open(os.path.join(UPLOADS, fname), "wb") as f:
                    f.write(raw)
                return self.send_json({"ok": True, "path": "media/uploads/" + fname})

            return self.send_json({"error": "not found"}, 404)
        except (ValueError, binascii.Error):
            return self.send_json({"error": "Неверный запрос"}, 400)


if __name__ == "__main__":
    publish_copy(read_data())
    port = int(os.environ.get("PORT", CONFIG.get("port", 8765)))
    print(f"Сайт:    http://localhost:{port}/")
    print(f"Кабинет: http://localhost:{port}/admin.html")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
