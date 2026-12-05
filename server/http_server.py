import json
import os
import secrets
import mimetypes
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote


class NetTalkHTTPServer:

    SESSION_COOKIE = "nettalk_session"
    SESSION_DURATION = 43200

    def __init__(self, host, port, auth, chat, web_dir):
        self.host = host
        self.port = port
        self.auth = auth
        self.chat = chat
        self.web_dir = os.path.abspath(web_dir)

        self.sessions = {}
        self.session_lock = __import__("threading").RLock()

        self.httpd = None

    # ==========================================
    # SESSION MANAGEMENT
    # ==========================================

    def create_session(self, account):
        token = secrets.token_urlsafe(32)

        with self.session_lock:
            self.sessions[token] = {
                "username": account["username"],
                "role": account["role"]
            }

        return token

    def get_session(self, token):
        if not token:
            return None

        with self.session_lock:
            return self.sessions.get(token)

    def remove_session(self, token):
        if not token:
            return

        with self.session_lock:
            account = self.sessions.pop(token, None)

        if account:
            self.chat.disconnect(account["username"], token)

    # ==========================================
    # HTTP HANDLER
    # ==========================================

    def create_handler(self):

        server_app = self

        class RequestHandler(BaseHTTPRequestHandler):

            def log_message(self, format_string, *args):
                print(
                    "[Chatting Website] "
                    + format_string % args
                )

            # ----------------------------------
            # RESPONSE HELPERS
            # ----------------------------------

            def send_json(self, data, status=200, extra_headers=None):
                body = json.dumps(
                    data,
                    ensure_ascii=False
                ).encode("utf-8")

                self.send_response(status)
                self.send_header(
                    "Content-Type",
                    "application/json; charset=utf-8"
                )
                self.send_header(
                    "Content-Length",
                    str(len(body))
                )
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self'; "
                    "script-src 'self'; "
                    "style-src 'self'; "
                    "img-src 'self' data:; "
                    "connect-src 'self'; "
                    "object-src 'none'; "
                    "base-uri 'self'; "
                    "frame-ancestors 'none'"
                )

                if extra_headers:
                    for name, value in extra_headers.items():
                        self.send_header(name, value)

                self.end_headers()
                self.wfile.write(body)

            def send_error_json(self, message, status=400):
                self.send_json(
                    {
                        "success": False,
                        "message": message
                    },
                    status
                )

            def redirect(self, location):
                self.send_response(302)
                self.send_header("Location", location)
                self.end_headers()

            # ----------------------------------
            # REQUEST DATA
            # ----------------------------------

            def read_json(self):
                try:
                    length = int(
                        self.headers.get("Content-Length", 0)
                    )

                    if length <= 0 or length > 100000:
                        return None

                    raw = self.rfile.read(length)
                    return json.loads(raw.decode("utf-8"))

                except (
                    ValueError,
                    UnicodeDecodeError,
                    json.JSONDecodeError
                ):
                    return None

            def get_token(self):
                cookie_header = self.headers.get("Cookie", "")

                cookie = SimpleCookie()

                try:
                    cookie.load(cookie_header)
                except Exception:
                    return None

                morsel = cookie.get(
                    server_app.SESSION_COOKIE
                )

                if morsel is None:
                    return None

                return morsel.value

            def get_current_account(self):
                token = self.get_token()
                session = server_app.get_session(token)

                if session is None:
                    return None

                account = server_app.auth.get_account(
                    session["username"]
                )

                if account is None:
                    server_app.remove_session(token)
                    return None

                if account["role"] != session["role"]:
                    server_app.remove_session(token)
                    return None

                return account

            def require_login(self):
                account = self.get_current_account()

                if account is None:
                    self.send_error_json(
                        "Silakan login terlebih dahulu.",
                        401
                    )
                    return None

                return account

            def require_admin(self):
                account = self.require_login()

                if account is None:
                    return None

                if account["role"] != "admin":
                    self.send_error_json(
                        "Akses hanya diperbolehkan untuk admin.",
                        403
                    )
                    return None

                return account

            def set_login_cookie(self, token):
                return {
                    "Set-Cookie": (
                        f"{server_app.SESSION_COOKIE}={token}; "
                        f"HttpOnly; SameSite=Strict; "
                        f"Path=/; Max-Age={server_app.SESSION_DURATION}"
                    )
                }

            def clear_login_cookie(self):
                return {
                    "Set-Cookie": (
                        f"{server_app.SESSION_COOKIE}=; "
                        "HttpOnly; SameSite=Strict; "
                        "Path=/; Max-Age=0"
                    )
                }

            def validate_origin(self):
                origin = self.headers.get("Origin")

                if not origin:
                    return True

                parsed_origin = urlparse(origin)
                host = self.headers.get("Host", "")

                return (
                    parsed_origin.netloc.lower()
                    == host.lower()
                    and parsed_origin.scheme in ("http", "https")
                )

            # ----------------------------------
            # STATIC FILES
            # ----------------------------------

            def serve_file(self, relative_path):
                relative_path = unquote(relative_path)

                if relative_path in ("", "/"):
                    relative_path = "auth.html"

                relative_path = relative_path.lstrip("/")

                file_path = os.path.abspath(
                    os.path.join(
                        server_app.web_dir,
                        relative_path
                    )
                )

                if not file_path.startswith(
                    server_app.web_dir + os.sep
                ):
                    self.send_error(403)
                    return

                if not os.path.isfile(file_path):
                    self.send_error(404)
                    return

                content_type, _ = mimetypes.guess_type(file_path)

                if content_type is None:
                    content_type = "application/octet-stream"

                if content_type.startswith("text/") or content_type in (
                    "application/javascript",
                    "application/json"
                ):
                    content_type += "; charset=utf-8"

                try:
                    with open(file_path, "rb") as file:
                        content = file.read()

                    self.send_response(200)
                    self.send_header(
                        "Content-Type",
                        content_type
                    )
                    self.send_header(
                        "Content-Length",
                        str(len(content))
                    )
                    self.send_header(
                        "X-Content-Type-Options",
                        "nosniff"
                    )
                    self.send_header(
                        "X-Frame-Options",
                        "DENY"
                    )
                    self.send_header(
                        "Content-Security-Policy",
                        "default-src 'self'; "
                        "script-src 'self'; "
                        "style-src 'self'; "
                        "img-src 'self' data:; "
                        "connect-src 'self'; "
                        "object-src 'none'; "
                        "base-uri 'self'; "
                        "frame-ancestors 'none'"
                    )
                    self.end_headers()
                    self.wfile.write(content)

                except OSError:
                    self.send_error(500)

            # ==================================
            # GET ROUTES
            # ==================================

            def do_GET(self):
                parsed = urlparse(self.path)
                path = parsed.path
                params = parse_qs(parsed.query)

                if path == "/":
                    self.serve_file("auth.html")
                    return

                if path == "/auth.html":
                    self.serve_file("auth.html")
                    return

                if path == "/admin":
                    self.serve_file("admin/login.html")
                    return

                if path == "/admin/login":
                    self.serve_file("admin/login.html")
                    return

                # ----------------------------------
                # PROTECTED PAGES
                # ----------------------------------

                if path == "/chat":
                    account = self.get_current_account()

                    if account is None or account["role"] != "user":
                        self.redirect("/")
                        return

                    self.serve_file("chat.html")
                    return

                if path == "/admin/dashboard":
                    account = self.get_current_account()

                    if account is None or account["role"] != "admin":
                        self.redirect("/admin/login")
                        return

                    self.serve_file("admin/dashboard.html")
                    return

                # ----------------------------------
                # PUBLIC API
                # ----------------------------------

                if path == "/api/setup-status":
                    self.send_json({
                        "admin_exists": server_app.auth.has_admin()
                    })
                    return

                # ----------------------------------
                # USER INFORMATION
                # ----------------------------------

                if path == "/api/me":
                    account = self.require_login()

                    if account is None:
                        return

                    self.send_json({
                        "success": True,
                        "account": account
                    })
                    return

                # ----------------------------------
                # ONLINE USERS
                # ----------------------------------
                
                
                if path == "/api/users":
                    account = self.require_login()

                    if account is None:
                        return

                    try:
                        token = self.get_token()

                        server_app.chat.heartbeat(
                            account["username"],
                            token
                        )

                        online_users = server_app.chat.get_online_users(
                            exclude=account["username"]
                        )

                        accounts = server_app.chat.storage.get_accounts()

                        users = [
                            username
                            for username in online_users
                            if accounts.get(username, {}).get("role") == "user"
                        ]

                        self.send_json({
                            "success": True,
                            "users": users
                        })

                    except Exception as error:
                        print("[ERROR API USERS]", repr(error))

                        self.send_json({
                            "success": False,
                            "message": str(error)
                        }, 500)

                    return

                
                # ----------------------------------
                # CHAT HISTORY
                # ----------------------------------

                if path == "/api/history":
                    account = self.require_login()

                    if account is None:
                        return

                    messages = server_app.chat.get_user_history(
                        account["username"]
                    )

                    self.send_json({
                        "success": True,
                        "messages": messages
                    })
                    return

                # ----------------------------------
                # NEW MESSAGES
                # ----------------------------------

                if path == "/api/messages/new":
                    account = self.require_login()

                    if account is None:
                        return

                    after_id = params.get(
                        "after",
                        ["0"]
                    )[0]

                    messages = server_app.chat.get_new_messages(
                        account["username"],
                        after_id
                    )

                    token = self.get_token()

                    server_app.chat.heartbeat(
                        account["username"],
                        token
                    )

                    self.send_json({
                        "success": True,
                        "messages": messages
                    })
                    return

                # ----------------------------------
                # ADMIN API
                # ----------------------------------

                if path == "/api/admin/status":
                    account = self.require_admin()

                    if account is None:
                        return

                    stats = server_app.chat.get_stats()

                    self.send_json({
                        "success": True,
                        "admin": account,
                        "stats": stats
                    })
                    return

                if path == "/api/admin/accounts":
                    account = self.require_admin()

                    if account is None:
                        return

                    accounts = server_app.auth.list_accounts()

                    self.send_json({
                        "success": True,
                        "accounts": accounts
                    })
                    return

                if path == "/api/admin/messages":
                    account = self.require_admin()

                    if account is None:
                        return

                    messages = server_app.chat.get_all_messages()

                    self.send_json({
                        "success": True,
                        "messages": messages
                    })
                    return

                # ----------------------------------
                # STATIC ASSETS (CSS, JS, IMAGES)
                # ----------------------------------

                if path.startswith("/api/"):
                    self.send_error(404)
                    return

                self.serve_file(path.lstrip("/"))

            # ==================================
            # POST ROUTES
            # ==================================

            def do_POST(self):
                parsed = urlparse(self.path)
                path = parsed.path

                if not self.validate_origin():
                    self.send_error_json(
                        "Origin request tidak valid.",
                        403
                    )
                    return

                data = self.read_json()

                if data is None:
                    self.send_error_json(
                        "Data JSON tidak valid."
                    )
                    return

                if path == "/api/register":
                    try:
                        account = server_app.auth.register(
                            data.get("username"),
                            data.get("password")
                        )

                        self.send_json({
                            "success": True,
                            "message": "Registrasi berhasil.",
                            "account": account
                        }, 201)

                    except ValueError as error:
                        self.send_error_json(str(error))

                    return

                # ----------------------------------
                # USER LOGIN
                # ----------------------------------

                if path == "/api/login":
                    account = server_app.auth.authenticate(
                        data.get("username"),
                        data.get("password")
                    )

                    if account is None:
                        self.send_error_json(
                            "Username atau password salah.",
                            401
                        )
                        return

                    if account["role"] != "user":
                        self.send_error_json(
                            "Gunakan halaman login admin.",
                            403
                        )
                        return

                    token = server_app.create_session(account)

                    server_app.chat.heartbeat(
                        account["username"],
                        token
                    )

                    self.send_json({
                        "success": True,
                        "message": "Login berhasil.",
                        "account": account
                    }, extra_headers=self.set_login_cookie(token))

                    return

                # ----------------------------------
                # FIRST ADMIN SETUP
                # ----------------------------------

                if path == "/api/admin/setup":
                    try:
                        account = server_app.auth.create_first_admin(
                            data.get("username"),
                            data.get("password")
                        )

                        token = server_app.create_session(account)

                        self.send_json({
                            "success": True,
                            "message": "Admin berhasil dibuat.",
                            "account": account
                        }, 201, self.set_login_cookie(token))

                    except ValueError as error:
                        self.send_error_json(str(error))

                    return

                # ----------------------------------
                # ADMIN LOGIN
                # ----------------------------------

                if path == "/api/admin/login":
                    account = server_app.auth.authenticate(
                        data.get("username"),
                        data.get("password")
                    )

                    if account is None or account["role"] != "admin":
                        self.send_error_json(
                            "Username atau password admin salah.",
                            401
                        )
                        return

                    token = server_app.create_session(account)

                    self.send_json({
                        "success": True,
                        "message": "Login admin berhasil.",
                        "account": account
                    }, extra_headers=self.set_login_cookie(token))

                    return

                # ----------------------------------
                # LOGOUT
                # ----------------------------------

                if path == "/api/logout":
                    token = self.get_token()

                    server_app.remove_session(token)

                    self.send_json({
                        "success": True,
                        "message": "Logout berhasil."
                    }, extra_headers=self.clear_login_cookie())

                    return

                # ----------------------------------
                # SEND CHAT MESSAGE
                # ----------------------------------

                if path == "/api/messages":
                    account = self.require_login()

                    if account is None:
                        return

                    if account["role"] != "user":
                        self.send_error_json(
                            "Admin tidak dapat menggunakan fitur chat pengguna.",
                            403
                        )
                        return

                    recipient = data.get("recipient")
                    message_text = data.get("text")

                    if not isinstance(recipient, str):
                        self.send_error_json(
                            "Penerima tidak valid."
                        )
                        return

                    if recipient != "Semua":
                        target = server_app.auth.get_account(recipient)

                        if target is None or target["role"] != "user":
                            self.send_error_json(
                                "Pengguna tujuan tidak ditemukan.",
                                404
                            )
                            return

                    try:
                        message = server_app.chat.send_message(
                            account["username"],
                            recipient,
                            message_text
                        )

                        self.send_json({
                            "success": True,
                            "message": message
                        }, 201)

                    except ValueError as error:
                        self.send_error_json(str(error))

                    return

                # ----------------------------------
                # ADMIN CREATE USER
                # ----------------------------------

                if path == "/api/admin/accounts":
                    account = self.require_admin()

                    if account is None:
                        return

                    try:
                        new_account = server_app.auth.create_user(
                            data.get("username"),
                            data.get("password")
                        )

                        self.send_json({
                            "success": True,
                            "message": "Akun berhasil dibuat.",
                            "account": new_account
                        }, 201)

                    except ValueError as error:
                        self.send_error_json(str(error))

                    return

                # ----------------------------------
                # ADMIN BROADCAST
                # ----------------------------------

                if path == "/api/admin/broadcast":
                    account = self.require_admin()

                    if account is None:
                        return

                    try:
                        message = server_app.chat.send_message(
                            account["username"],
                            "Semua",
                            data.get("text")
                        )

                        self.send_json({
                            "success": True,
                            "message": "Pengumuman berhasil dikirim.",
                            "data": message
                        }, 201)

                    except ValueError as error:
                        self.send_error_json(str(error))

                    return

                self.send_error(404)

            # ==================================
            # DELETE ROUTES
            # ==================================

            def do_DELETE(self):
                parsed = urlparse(self.path)
                path = parsed.path

                if not self.validate_origin():
                    self.send_error_json(
                        "Origin request tidak valid.",
                        403
                    )
                    return

                prefix = "/api/admin/accounts/"

                if path.startswith(prefix):
                    account = self.require_admin()

                    if account is None:
                        return

                    username = unquote(
                        path[len(prefix):]
                    )

                    try:
                        server_app.auth.delete_user(username)

                        self.send_json({
                            "success": True,
                            "message": "Akun berhasil dihapus."
                        })

                    except ValueError as error:
                        self.send_error_json(str(error))

                    return

                self.send_error(404)

        return RequestHandler

    # ==========================================
    # START SERVER
    # ==========================================

    def serve_forever(self):
        handler = self.create_handler()

        self.httpd = ThreadingHTTPServer(
            (self.host, self.port),
            handler
        )

        self.httpd.daemon_threads = True

        print("=" * 45)
        print("             CHATTING WEBSITE SERVER")
        print("=" * 45)
        print(f"Server berjalan di: http://{self.host}:{self.port}")
        print(f"Halaman pengguna  : http://{self.host}:{self.port}/")
        print(f"Halaman admin     : http://{self.host}:{self.port}/admin")
        print("=" * 45)

        try:
            self.httpd.serve_forever()

        except KeyboardInterrupt:
            print("\nServer sedang dihentikan...")

        finally:
            self.httpd.server_close()
            print("Chatting website server berhenti.")