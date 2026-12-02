
from pathlib import Path
from getpass import getpass

from server.auth import AccountStore


BASE_DIR = Path(__file__).resolve().parent

auth = AccountStore(
    BASE_DIR / "storage" / "accounts.json"
)


def create_account(role):

    print(f"\n=== PEMBUATAN AKUN {role.upper()} ===")

    username = input("Username: ").strip()

    password = getpass("Password: ")

    confirm = getpass("Konfirmasi password: ")

    if password != confirm:

        print("Password tidak sama.")

        return

    try:

        auth.create_account(
            username,
            password,
            role
        )

        print(
            f"Akun {username} berhasil dibuat sebagai {role}."
        )

    except ValueError as error:

        print("Gagal:", error)


def main():

    print("================================")
    print("       NETTALK ACCOUNT SETUP")
    print("================================")

    # Membuat administrator pertama
    if not auth.has_admin():

        print("\nBelum ada akun administrator.")

        create_account("admin")

    else:

        print("\nAkun administrator sudah tersedia.")

    # Membuat akun pengguna
    while True:

        choice = input(
            "\nApakah ingin membuat akun USER? (y/n): "
        ).lower().strip()

        if choice != "y":
            break

        create_account("user")

    print("\nProses pembuatan akun selesai.")


if __name__ == "__main__":
    main()
