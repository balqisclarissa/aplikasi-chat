import os
from pathlib import Path

from server.storage import JSONStorage
from server.auth import AuthManager
from server.chat import ChatManager
from server.http_server import NetTalkHTTPServer


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

STORAGE_DIR = BASE_DIR / "storage"
WEB_DIR = BASE_DIR / "client" / "web"

HOST = os.environ.get("NETTALK_HOST", "127.0.0.1")

PORT = int(
    os.environ.get("NETTALK_PORT", "8000")
)


# ==========================================
# INITIALIZE APPLICATION
# ==========================================

def create_application():

    # Initialize JSON storage
    storage = JSONStorage(
        str(STORAGE_DIR)
    )

    # Initialize authentication manager
    auth = AuthManager(storage)

    # Initialize chat manager
    chat = ChatManager(storage)

    # Initialize HTTP server
    http_server = NetTalkHTTPServer(
        host=HOST,
        port=PORT,
        auth=auth,
        chat=chat,
        web_dir=str(WEB_DIR)
    )

    return http_server


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    print()
    print("=" * 50)
    print("              NETTALK APPLICATION")
    print("=" * 50)

    print("[1] Initializing application...")

    try:
        server = create_application()

        print("[2] Storage initialized.")
        print("[3] Authentication initialized.")
        print("[4] Chat manager initialized.")
        print("[5] HTTP server initialized.")

        print()
        print("Application is ready.")
        print()

        server.serve_forever()

    except OSError as error:
        print()
        print("[ERROR] Server could not be started.")
        print(f"Details: {error}")

        print()
        print("Periksa apakah port yang digunakan sudah tersedia.")

    except Exception as error:
        print()
        print("[ERROR] Application failed.")
        print(f"Details: {error}")

        raise


if __name__ == "__main__":
    main()
    