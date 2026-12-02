
import json
import secrets
import threading
import time

from http.cookies import SimpleCookie
from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer
)

from pathlib import Path
from urllib.parse import urlparse, unquote

from server.chat_server import MAX_MESSAGE_LENGTH


class NetTalkHTTPServer:

    SESSION_DURATION = 12 * 60 * 60

    def __init__(
        self,
        host,
        port,
        chat_server,
        store,
        auth
    ):

        self.host = host
        self.port = port

        self.chat_server = chat_server
        self.store = store
        self.auth = auth

        self.sessions = {}
        self.sessions_lock = threading.Lock()

        self.dashboard_dir = (
            Path(__file__).resolve().parent.parent
            / "dashboard"
        )

        outer = self

        class Handler(BaseHTTPRequestHandler):

            def log_message(self, fmt, *args):
                print("[HTTP]", fmt % args)

            # Mengirim respons HTTP
            def send_data(
                self,
                body,
                content_type,
                status=200,
                headers=None
            ):

                self.send_response(status)

                self.send_header(
                    "Content-Type",
                    content_type
                )

                self.send_header(
                    "Content-Length",
                    str(len(body))
                )

                self.send_header(
                    "Cache-Control",
                    "no-store"
                )

                self.send_header(
                    "X-Content-Type-Options",
                    "nosniff"
                )

                for key, value in (headers or {}).items():
                    self.send_header(key, value)

                self.end_headers()

                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            # Mengirim JSON
            def send_json(self, data, status=200, headers=None):

                body = json.dumps(
                    data,
                    ensure_ascii=False
                ).encode("utf-8")

                self.send_data(
                    body,
                    "application/json; charset=utf-8",
                    status,
                    headers
                )

            # Membaca JSON dari request
            def read_json(self):

                length = int(
                    self.headers.get(
                        "Content-Length",
                        "0"
                    )
                )

                if length <= 0 or length > 10000:

                    raise ValueError(
                        "Ukuran data tidak valid."
                    )

                raw = self.rfile.read(length)

                data = json.loads(
                    raw.decode("utf-8")
                )

                if not isinstance(data, dict):

                    raise ValueError(
                        "Format data harus berupa object JSON."
                    )

                return data

            # Memuat file HTML, CSS, JavaScript
            def serve_static(self, filename, content_type):

                path = outer.dashboard_dir / filename

                if not path.is_file():

                    self.send_json({

                        "error": (
                            f"File {filename} tidak ditemukan."
                        )

                    }, 404)

                    return

                body = path.read_bytes()

                self.send_data(
                    body,
                    content_type
                )

            # Mengambil session browser
            def get_session(self):

                cookie = SimpleCookie()

                cookie.load(
                    self.headers.get("Cookie", "")
                )

                morsel = cookie.get(
                    "nettalk_session"
                )

                if not morsel:
                    return None

                token = morsel.value

                with outer.sessions_lock:

                    session = outer.sessions.get(token)

                    if not session:
                        return None

                    if session["expires"] < time.time():

                        del outer.sessions[token]

                        return None

                    return session

            # Memeriksa hak akses admin
            def require_admin(self):

                session = self.get_session()

                if (
                    not session
                    or session["role"] != "admin"
                ):

                    self.send_json({

                        "error": (
                            "Silakan login sebagai administrator."
                        )

                    }, 401)

                    return None

                return session

            # Membuat session admin
            def create_admin_session(self, account):

                token = secrets.token_urlsafe(32)

                with outer.sessions_lock:

                    outer.sessions[token] = {

                        "username": account["username"],

                        "role": "admin",

                        "expires": (
                            time.time()
                            + outer.SESSION_DURATION
                        )

                    }

                return {

                    "Set-Cookie": (
                        f"nettalk_session={token}; "
                        "HttpOnly; SameSite=Strict; "
                        "Path=/; Max-Age=43200"
                    )

                }

            # GET Request
            def do_GET(self):

                path = urlparse(self.path).path

                # Halaman utama
                if path in ("/", "/login", "/setup"):

                    if not outer.auth.has_admin():

                        self.serve_static(
                            "setup.html",
                            "text/html; charset=utf-8"
                        )

                        return

                    session = self.get_session()

                    if (
                        session
                        and session["role"] == "admin"
                    ):

                        self.serve_static(
                            "index.html",
                            "text/html; charset=utf-8"
                        )

                    else:

                        self.serve_static(
                            "login.html",
                            "text/html; charset=utf-8"
                        )

                    return

                # File CSS
                if path == "/style.css":

                    self.serve_static(
                        "style.css",
                        "text/css; charset=utf-8"
                    )

                    return

                # File JavaScript login
                if path == "/login.js":

                    self.serve_static(
                        "login.js",
                        "application/javascript; charset=utf-8"
                    )

                    return

                # File JavaScript setup
                if path == "/setup.js":

                    self.serve_static(
                        "setup.js",
                        "application/javascript; charset=utf-8"
                    )

                    return

                # File JavaScript dashboard khusus admin
                if path == "/app.js":

                    if not self.require_admin():
                        return

                    self.serve_static(
                        "app.js",
                        "application/javascript; charset=utf-8"
                    )

                    return

                # API admin
                if path in (
                    "/api/status",
                    "/api/users",
                    "/api/messages",
                    "/api/accounts"
                ):

                    session = self.require_admin()

                    if not session:
                        return

                    if path == "/api/status":

                        users = (
                            outer.chat_server.get_online_users()
                        )

                        self.send_json({

                            "application": "NetTalk",

                            "status": "running",

                            "online_users": len(users),

                            "users": users,

                            "total_messages": outer.store.count(),

                            "admin": session["username"]

                        })

                    elif path == "/api/users":

                        users = (
                            outer.chat_server.get_online_users()
                        )

                        self.send_json({

                            "users": users,

                            "count": len(users)

                        })

                    elif path == "/api/messages":

                        self.send_json({

                            "messages": outer.store.recent(50)

                        })

                    elif path == "/api/accounts":

                        self.send_json({

                            "accounts": outer.auth.list_accounts()

                        })

                    return

                if path == "/favicon.ico":

                    self.send_data(
                        b"",
                        "image/x-icon",
                        204
                    )

                    return

                self.send_json({

                    "error": "Endpoint tidak ditemukan."

                }, 404)

            # POST Request
            def do_POST(self):

                path = urlparse(self.path).path

                try:

                    # Registrasi user dari desktop GUI
                    if path == "/api/register":

                        if not outer.auth.has_admin():

                            self.send_json({

                                "error": (
                                    "Sistem belum siap. "
                                    "Admin harus dibuat terlebih dahulu."
                                )

                            }, 403)

                            return

                        data = self.read_json()

                        username = str(
                            data.get("username", "")
                        )

                        password = str(
                            data.get("password", "")
                        )

                        outer.auth.register_user(
                            username,
                            password
                        )

                        self.send_json({

                            "success": True,

                            "message": (
                                "Registrasi berhasil. "
                                "Silakan login."
                            )

                        }, 201)

                        return

                    # Membuat admin pertama
                    if path == "/api/setup-admin":

                        if outer.auth.has_admin():

                            self.send_json({

                                "error": (
                                    "Admin sudah tersedia. "
                                    "Silakan login."
                                )

                            }, 409)

                            return

                        data = self.read_json()

                        username = str(
                            data.get("username", "")
                        )

                        password = str(
                            data.get("password", "")
                        )

                        outer.auth.create_first_admin(
                            username,
                            password
                        )

                        account = outer.auth.authenticate(
                            username,
                            password
                        )

                        headers = self.create_admin_session(
                            account
                        )

                        self.send_json({

                            "success": True,

                            "message": (
                                "Akun administrator berhasil dibuat."
                            )

                        }, 201, headers)

                        return

                    # Login admin
                    if path == "/api/login":

                        data = self.read_json()

                        username = str(
                            data.get("username", "")
                        ).strip()

                        password = str(
                            data.get("password", "")
                        )

                        account = outer.auth.authenticate(
                            username,
                            password
                        )

                        if not account:

                            self.send_json({

                                "error": (
                                    "Username atau password salah."
                                )

                            }, 401)

                            return

                        if account["role"] != "admin":

                            self.send_json({

                                "error": (
                                    "Akses ditolak. "
                                    "Halaman ini khusus Admin."
                                )

                            }, 403)

                            return

                        headers = self.create_admin_session(
                            account
                        )

                        self.send_json({

                            "success": True,

                            "message": "Login berhasil."

                        }, 200, headers)

                        return

                    # Logout admin
                    if path == "/api/logout":

                        cookie = SimpleCookie()

                        cookie.load(
                            self.headers.get("Cookie", "")
                        )

                        morsel = cookie.get(
                            "nettalk_session"
                        )

                        if morsel:

                            with outer.sessions_lock:

                                outer.sessions.pop(
                                    morsel.value,
                                    None
                                )

                        self.send_json({

                            "success": True,

                            "message": "Logout berhasil."

                        }, headers={

                            "Set-Cookie": (
                                "nettalk_session=; "
                                "HttpOnly; SameSite=Strict; "
                                "Path=/; Max-Age=0"
                            )

                        })

                        return

                    # Admin membuat akun user
                    if path == "/api/accounts":

                        if not self.require_admin():
                            return

                        data = self.read_json()

                        outer.auth.create_user(
                            str(data.get("username", "")),
                            str(data.get("password", ""))
                        )

                        self.send_json({

                            "success": True,

                            "message": "Akun user berhasil dibuat."

                        }, 201)

                        return

                    # Mengirim pengumuman
                    if path == "/api/broadcast":

                        if not self.require_admin():
                            return

                        data = self.read_json()

                        message = str(
                            data.get("message", "")
                        ).strip()

                        if not message:

                            self.send_json({

                                "error": (
                                    "Pesan pengumuman tidak boleh kosong."
                                )

                            }, 400)

                            return

                        if len(message) > MAX_MESSAGE_LENGTH:

                            self.send_json({

                                "error": "Pesan terlalu panjang."

                            }, 400)

                            return

                        delivered = (
                            outer.chat_server.broadcast_from_http(
                                message
                            )
                        )

                        self.send_json({

                            "success": True,

                            "message": (
                                "Pengumuman berhasil dikirim."
                            ),

                            "delivered_to": delivered

                        })

                        return

                    self.send_json({

                        "error": "Endpoint tidak ditemukan."

                    }, 404)

                except ValueError as error:

                    self.send_json({

                        "error": str(error)

                    }, 400)

                except (
                    UnicodeDecodeError,
                    json.JSONDecodeError
                ):

                    self.send_json({

                        "error": "Format JSON tidak valid."

                    }, 400)

            # DELETE Request
            def do_DELETE(self):

                path = urlparse(self.path).path

                if not path.startswith("/api/accounts/"):

                    self.send_json({

                        "error": "Endpoint tidak ditemukan."

                    }, 404)

                    return

                if not self.require_admin():
                    return

                username = unquote(
                    path.split("/", 3)[-1]
                )

                deleted = outer.auth.delete_user(username)

                if not deleted:

                    self.send_json({

                        "error": (
                            "Akun tidak ditemukan "
                            "atau bukan akun User."
                        )

                    }, 404)

                    return

                self.send_json({

                    "success": True,

                    "message": (
                        f"Akun {username} berhasil dihapus."
                    )

                })

        self.httpd = ThreadingHTTPServer(
            (host, port),
            Handler
        )

    def serve_forever(self):

        print(
            f"[HTTP] Dashboard aktif di "
            f"http://{self.host}:{self.port}"
        )

        self.httpd.serve_forever()

    def shutdown(self):

        self.httpd.shutdown()

        self.httpd.server_close()

        with self.sessions_lock:
            self.sessions.clear()
