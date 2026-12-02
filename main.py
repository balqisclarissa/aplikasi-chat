
import threading
from pathlib import Path

from server.auth import AccountStore
from server.storage import MessageStore
from server.chat_server import ChatServer
from server.http_server import NetTalkHTTPServer


def main():

    project_dir = Path(__file__).resolve().parent

    # Database akun
    auth = AccountStore(
        project_dir / "storage" / "accounts.json"
    )

    # Database pesan
    store = MessageStore(
        project_dir / "storage" / "messages.json"
    )

    # TCP Chat Server
    chat_server = ChatServer(
        "0.0.0.0",
        9900,
        store,
        auth
    )

    # HTTP Server
    http_server = NetTalkHTTPServer(
        "0.0.0.0",
        8000,
        chat_server,
        store,
        auth
    )

    # TCP Server dijalankan pada thread terpisah
    tcp_thread = threading.Thread(
        target=chat_server.start,
        daemon=True
    )

    tcp_thread.start()

    print("\n" + "=" * 48)
    print("       NETTALK COMMUNICATION SYSTEM")
    print("=" * 48)

    print("[TCP]  Server       : Port 9900")
    print("[HTTP] Dashboard    : Port 8000")

    print(
        "[WEB]  Admin Portal : http://127.0.0.1:8000"
    )

    print(
        "[GUI]  User App     : py client/gui/app.py"
    )

    print("=" * 48)

    if not auth.has_admin():

        print(
            "[SYSTEM] Administrator belum dibuat."
        )

        print(
            "[SYSTEM] Buat akun Admin melalui website."
        )

    try:

        http_server.serve_forever()

    except KeyboardInterrupt:

        print("\nMenghentikan server NetTalk...")

    finally:

        chat_server.stop()

        http_server.shutdown()

        tcp_thread.join(timeout=2)

        print("[SYSTEM] Server NetTalk dihentikan.")


if __name__ == "__main__":
    main()
