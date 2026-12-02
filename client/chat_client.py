
import socket
import threading
import json
import argparse

from datetime import datetime
from getpass import getpass


print_lock = threading.Lock()
stop_event = threading.Event()


def safe_print(*args, **kwargs):

    with print_lock:
        print(*args, **kwargs, flush=True)


def send_json(sock, data):

    message = (
        json.dumps(
            data,
            ensure_ascii=False
        ) + "\n"
    ).encode("utf-8")

    sock.sendall(message)


def show_message(message, my_username):

    sender = message.get("sender", "Unknown")
    recipient = message.get("recipient", "Semua")
    text = message.get("text", "")

    timestamp = message.get("timestamp", "")

    try:

        parsed = datetime.fromisoformat(
            timestamp.replace("Z", "+00:00")
        )

        time_label = parsed.astimezone().strftime(
            "%H:%M:%S"
        )

    except (ValueError, TypeError):

        time_label = "--:--:--"

    if sender == my_username:

        safe_print(
            f"\n[{time_label}] "
            f"Kamu → {recipient}: {text}"
        )

    else:

        safe_print(
            f"\n[{time_label}] "
            f"{sender} → {recipient}: {text}"
        )


def receive_messages(
    sock,
    username,
    login_event,
    login_success
):

    try:

        reader = sock.makefile(
            "r",
            encoding="utf-8",
            newline="\n"
        )

        for line in reader:

            if not line:
                break

            try:

                event = json.loads(line)

            except json.JSONDecodeError:
                continue

            event_type = event.get("type")

            if event_type == "welcome":

                safe_print(
                    f"\n[SYSTEM] {event.get('text')}"
                )

                safe_print(
                    f"[SYSTEM] Role: "
                    f"{event.get('role', 'user')}"
                )

                safe_print(
                    "Pengguna online: "
                    + ", ".join(event.get("users", []))
                )

                login_success.set()
                login_event.set()

            elif event_type == "chat":

                show_message(
                    event.get("message", {}),
                    username
                )

            elif event_type == "system":

                safe_print(
                    f"\n[SYSTEM] {event.get('text')}"
                )

            elif event_type == "users":

                safe_print(
                    "\n[ONLINE] "
                    + ", ".join(event.get("users", []))
                )

            elif event_type == "history":

                safe_print("\n========== RIWAYAT PESAN ==========")

                messages = event.get("messages", [])

                for message in reversed(messages):

                    show_message(
                        message,
                        username
                    )

                safe_print("\n===================================")

            elif event_type == "error":

                safe_print(
                    f"\n[ERROR] {event.get('text')}"
                )

                if not login_event.is_set():
                    login_event.set()
                    stop_event.set()

    except (ConnectionError, OSError) as error:

        safe_print(
            f"\n[SYSTEM] Koneksi bermasalah: {error}"
        )

    finally:

        if not login_event.is_set():
            login_event.set()

        stop_event.set()

        safe_print(
            "\n[SYSTEM] Koneksi ke server terputus."
        )


def main():

    parser = argparse.ArgumentParser(
        description="NetTalk Chat Client"
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=9900
    )

    parser.add_argument(
        "--username",
        default=None
    )

    args = parser.parse_args()

    stop_event.clear()

    print("\n================================")
    print("         NETTALK USER LOGIN")
    print("================================")

    username = (
        args.username
        or input("Username: ")
    ).strip()

    password = getpass("Password: ")

    if not username or not password:

        print("Username dan password wajib diisi.")

        return

    try:

        sock = socket.create_connection(
            (args.host, args.port),
            timeout=10
        )

        sock.settimeout(None)

    except OSError as error:

        print(
            f"Gagal terhubung ke server: {error}"
        )

        return

    try:

        send_json(sock, {
            "type": "login",
            "username": username,
            "password": password
        })

    except OSError as error:

        print(
            f"Gagal mengirim data login: {error}"
        )

        sock.close()

        return

    login_event = threading.Event()
    login_success = threading.Event()

    receiver = threading.Thread(
        target=receive_messages,
        args=(
            sock,
            username,
            login_event,
            login_success
        ),
        daemon=True
    )

    receiver.start()

    # Menunggu respons autentikasi
    if not login_event.wait(timeout=10):

        print(
            "Server tidak memberikan respons login."
        )

        sock.close()

        return

    if not login_success.is_set():

        print(
            "Login gagal. Periksa akun dan password."
        )

        sock.close()

        return

    print("\n================================")
    print("          NETTALK CHAT")
    print("================================")

    print("Tulis pesan       : Broadcast")
    print("/to USER PESAN    : Pesan pribadi")
    print("/users            : Daftar pengguna online")
    print("/history          : Riwayat pesan")
    print("/help             : Bantuan")
    print("/quit             : Keluar")

    try:

        while not stop_event.is_set():

            text = input("\n> ").strip()

            if not text:
                continue

            if stop_event.is_set():
                break

            if text == "/quit":

                send_json(sock, {
                    "type": "quit"
                })

                break

            elif text == "/users":

                send_json(sock, {
                    "type": "users"
                })

            elif text == "/history":

                send_json(sock, {
                    "type": "history"
                })

            elif text == "/help":

                print("\nDaftar perintah:")
                print("/to USER PESAN")
                print("/users")
                print("/history")
                print("/quit")

            elif text.startswith("/to "):

                parts = text.split(" ", 2)

                if len(parts) < 3 or not parts[2].strip():

                    print("Format: /to USER PESAN")

                    continue

                send_json(sock, {
                    "type": "message",
                    "recipient": parts[1],
                    "text": parts[2]
                })

            elif text.startswith("/"):

                print("Perintah tidak dikenal.")

            else:

                send_json(sock, {
                    "type": "message",
                    "recipient": "Semua",
                    "text": text
                })

    except (KeyboardInterrupt, EOFError):

        print("\nMenutup aplikasi...")

    except (ConnectionError, OSError) as error:

        print(f"Koneksi bermasalah: {error}")

    finally:

        stop_event.set()

        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        sock.close()

        print("NetTalk client ditutup.")


if __name__ == "__main__":
    main()
