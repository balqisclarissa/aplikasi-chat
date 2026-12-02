
import socket
import threading
import json
import uuid

from datetime import datetime, timezone


MAX_MESSAGE_LENGTH = 1000


class ClientConnection:

    def __init__(self, sock, address, username, role):

        self.sock = sock
        self.address = address
        self.username = username
        self.role = role

        self.send_lock = threading.Lock()


class ChatServer:

    def __init__(self, host, port, store, auth):

        self.host = host
        self.port = port

        self.store = store
        self.auth = auth

        self.clients = {}

        self.clients_lock = threading.RLock()

        self.server_socket = None

        self.stop_event = threading.Event()

    # Menjalankan TCP Server
    def start(self):

        self.server_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        self.server_socket.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )

        self.server_socket.bind(
            (self.host, self.port)
        )

        self.server_socket.listen(50)

        self.server_socket.settimeout(1)

        print(
            f"[TCP] Server aktif di {self.host}:{self.port}"
        )

        print("[TCP] Menunggu koneksi pengguna...")

        while not self.stop_event.is_set():

            try:

                client_socket, address = (
                    self.server_socket.accept()
                )

            except socket.timeout:
                continue

            except OSError:
                break

            # Satu thread untuk setiap client
            worker = threading.Thread(
                target=self.handle_client,
                args=(client_socket, address),
                daemon=True
            )

            worker.start()

    def stop(self):

        self.stop_event.set()

        if self.server_socket:

            try:
                self.server_socket.close()
            except OSError:
                pass

        with self.clients_lock:
            clients = list(self.clients.values())

        for client in clients:

            try:
                client.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

            try:
                client.sock.close()
            except OSError:
                pass

    # Mengirim data JSON
    @staticmethod
    def send_json(connection, payload):

        data = (
            json.dumps(
                payload,
                ensure_ascii=False
            ) + "\n"
        ).encode("utf-8")

        try:

            with connection.send_lock:
                connection.sock.sendall(data)

            return True

        except OSError:
            return False

    @staticmethod
    def send_raw(sock, payload):

        data = (
            json.dumps(
                payload,
                ensure_ascii=False
            ) + "\n"
        ).encode("utf-8")

        sock.sendall(data)

    # Mengambil daftar pengguna online
    def get_online_users(self):

        with self.clients_lock:

            return sorted(
                self.clients.keys(),
                key=str.lower
            )

    # Mengirim event ke semua pengguna
    def broadcast_event(self, payload, exclude=None):

        with self.clients_lock:

            recipients = [
                client
                for username, client in self.clients.items()
                if username != exclude
            ]

        failed = []

        for client in recipients:

            if not self.send_json(client, payload):
                failed.append(client)

        for client in failed:
            self.remove_client(client)

    # Menghapus koneksi client
    def remove_client(self, connection):

        if connection is None:
            return

        with self.clients_lock:

            current = self.clients.get(
                connection.username
            )

            if current is not connection:
                return

            del self.clients[connection.username]

        try:
            connection.sock.close()
        except OSError:
            pass

        print(
            f"[TCP] {connection.username} terputus."
        )

        self.broadcast_event({

            "type": "system",

            "text": (
                f"{connection.username} keluar dari NetTalk."
            )

        })

        self.broadcast_event({

            "type": "users",

            "users": self.get_online_users()

        })

    # Riwayat pesan sesuai pengguna
    def get_user_history(self, username):

        messages = self.store.recent(500)

        filtered = [
            message
            for message in messages
            if (
                message.get("recipient", "").lower() == "semua"
                or message.get("recipient", "").lower() == username.lower()
                or message.get("sender", "").lower() == username.lower()
            )
        ]

        return filtered[-30:]

    # Menangani setiap koneksi
    def handle_client(self, sock, address):

        connection = None
        reader = None

        try:

            reader = sock.makefile(
                "r",
                encoding="utf-8",
                newline="\n"
            )

            first_line = reader.readline()

            if not first_line:
                return

            login_data = json.loads(first_line)

            if not isinstance(login_data, dict):
                return

            if login_data.get("type") != "login":

                self.send_raw(sock, {

                    "type": "error",

                    "text": "Format login tidak valid."

                })

                return

            username = str(
                login_data.get("username", "")
            ).strip()

            password = str(
                login_data.get("password", "")
            )

            account = self.auth.authenticate(
                username,
                password
            )

            if account is None:

                self.send_raw(sock, {

                    "type": "error",

                    "text": "Username atau password salah."

                })

                return

            if account["role"] != "user":

                self.send_raw(sock, {

                    "type": "error",

                    "text": (
                        "Akun Admin hanya dapat masuk "
                        "melalui dashboard web."
                    )

                })

                return

            username = account["username"]

            with self.clients_lock:

                existing = [
                    name.lower()
                    for name in self.clients
                ]

                if username.lower() in existing:

                    self.send_raw(sock, {

                        "type": "error",

                        "text": "Akun sedang digunakan."

                    })

                    return

                connection = ClientConnection(
                    sock,
                    address,
                    username,
                    account["role"]
                )

                self.clients[username] = connection

            print(
                f"[TCP] {username} terhubung dari "
                f"{address[0]}:{address[1]}"
            )

            self.send_json(connection, {

                "type": "welcome",

                "username": username,

                "role": account["role"],

                "users": self.get_online_users(),

                "text": f"Selamat datang, {username}!"

            })

            self.send_json(connection, {

                "type": "history",

                "messages": self.get_user_history(username)

            })

            self.broadcast_event({

                "type": "system",

                "text": f"{username} bergabung ke NetTalk."

            }, exclude=username)

            self.broadcast_event({

                "type": "users",

                "users": self.get_online_users()

            })

            for line in reader:

                if not line:
                    break

                try:

                    data = json.loads(line)

                    if not isinstance(data, dict):
                        continue

                except json.JSONDecodeError:

                    self.send_json(connection, {

                        "type": "error",

                        "text": "Format pesan tidak valid."

                    })

                    continue

                self.process_event(
                    connection,
                    data
                )

        except (
            ConnectionError,
            OSError,
            socket.timeout,
            json.JSONDecodeError
        ):
            pass

        finally:

            if reader:

                try:
                    reader.close()
                except OSError:
                    pass

            if connection:

                self.remove_client(connection)

            else:

                try:
                    sock.close()
                except OSError:
                    pass

    # Memproses pesan dari client
    def process_event(self, sender, data):

        event_type = data.get("type")

        if event_type == "message":

            text = str(
                data.get("text", "")
            ).strip()

            recipient = str(
                data.get("recipient", "Semua")
            ).strip() or "Semua"

            if not text:

                self.send_json(sender, {

                    "type": "error",

                    "text": "Pesan tidak boleh kosong."

                })

                return

            if len(text) > MAX_MESSAGE_LENGTH:

                self.send_json(sender, {

                    "type": "error",

                    "text": "Pesan terlalu panjang."

                })

                return

            self.deliver_message(
                sender,
                recipient,
                text
            )

        elif event_type == "users":

            self.send_json(sender, {

                "type": "users",

                "users": self.get_online_users()

            })

        elif event_type == "history":

            self.send_json(sender, {

                "type": "history",

                "messages": self.get_user_history(
                    sender.username
                )

            })

        elif event_type == "quit":

            try:
                sender.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        else:

            self.send_json(sender, {

                "type": "error",

                "text": "Perintah tidak dikenal."

            })

    # Membuat data pesan
    def create_message(self, sender, recipient, text):

        return {

            "id": str(uuid.uuid4()),

            "timestamp": datetime.now(
                timezone.utc
            ).astimezone().isoformat(),

            "sender": sender,

            "recipient": recipient,

            "text": text

        }

    # Mengirim pesan pribadi atau broadcast
    def deliver_message(self, sender, recipient, text):

        if recipient.lower() == "semua":

            with self.clients_lock:

                recipients = list(self.clients.values())

            recipient_label = "Semua"

        else:

            with self.clients_lock:

                target = next(
                    (
                        client
                        for name, client in self.clients.items()
                        if name.lower() == recipient.lower()
                    ),
                    None
                )

                sender_connection = self.clients.get(
                    sender.username
                )

            if target is None:

                self.send_json(sender, {

                    "type": "error",

                    "text": (
                        f"Pengguna {recipient} "
                        "tidak ditemukan atau offline."
                    )

                })

                return

            recipients = [target]

            if (
                sender_connection
                and sender_connection is not target
            ):

                recipients.append(sender_connection)

            recipient_label = target.username

        message = self.create_message(
            sender.username,
            recipient_label,
            text
        )

        self.store.add(message)

        payload = {

            "type": "chat",

            "message": message

        }

        failed = []

        for client in recipients:

            if not self.send_json(client, payload):
                failed.append(client)

        for client in failed:
            self.remove_client(client)

    # Mengirim pengumuman dari Admin
    def broadcast_from_http(self, text):

        message = self.create_message(
            "Admin Web",
            "Semua",
            text
        )

        self.store.add(message)

        with self.clients_lock:

            recipients = list(self.clients.values())

        payload = {

            "type": "chat",

            "message": message

        }

        delivered = 0
        failed = []

        for client in recipients:

            if self.send_json(client, payload):
                delivered += 1

            else:
                failed.append(client)

        for client in failed:
            self.remove_client(client)

        return delivered
