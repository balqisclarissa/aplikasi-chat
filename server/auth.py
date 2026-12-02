
import json
import re
import hashlib
import hmac
import secrets
import threading

from pathlib import Path
from datetime import datetime, timezone


class AccountStore:

    ITERATIONS = 310000

    def __init__(self, file_path):

        self.file_path = Path(file_path)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.lock = threading.RLock()

        if not self.file_path.exists():
            self.file_path.write_text(
                "[]",
                encoding="utf-8"
            )

    def read_accounts(self):

        try:
            data = json.loads(
                self.file_path.read_text(
                    encoding="utf-8"
                )
            )

            return data if isinstance(data, list) else []

        except (OSError, json.JSONDecodeError):
            return []

    def save_accounts(self, accounts):

        temp_file = self.file_path.with_suffix(".tmp")

        temp_file.write_text(
            json.dumps(
                accounts,
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        temp_file.replace(self.file_path)

    @staticmethod
    def validate_username(username):

        username = username.strip()

        if not re.fullmatch(
            r"[A-Za-z0-9_.-]{3,20}",
            username
        ):
            raise ValueError(
                "Username harus 3-20 karakter. "
                "Gunakan huruf, angka, titik, "
                "underscore, atau tanda hubung."
            )

        return username

    @staticmethod
    def validate_password(password):

        if not isinstance(password, str):
            raise ValueError("Password tidak valid.")

        if not 8 <= len(password) <= 128:
            raise ValueError(
                "Password harus terdiri dari 8-128 karakter."
            )

    def hash_password(self, password):

        salt = secrets.token_bytes(16)

        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            self.ITERATIONS
        )

        return (
            f"pbkdf2_sha256${self.ITERATIONS}"
            f"${salt.hex()}${hashed.hex()}"
        )

    def verify_password(self, password, stored_hash):

        try:

            algorithm, iterations, salt, expected = (
                stored_hash.split("$")
            )

            if algorithm != "pbkdf2_sha256":
                return False

            iterations = int(iterations)

            if not 100000 <= iterations <= 1000000:
                return False

            actual = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(salt),
                iterations
            )

            return hmac.compare_digest(
                actual.hex(),
                expected
            )

        except (ValueError, TypeError, AttributeError):
            return False

    def _add_account(self, username, password, role):

        username = self.validate_username(username)

        self.validate_password(password)

        if role not in ("admin", "user"):
            raise ValueError("Role tidak valid.")

        accounts = self.read_accounts()

        for account in accounts:

            if account["username"].lower() == username.lower():

                raise ValueError(
                    "Username sudah digunakan."
                )

        accounts.append({

            "username": username,

            "password_hash": self.hash_password(password),

            "role": role,

            "created_at": datetime.now(
                timezone.utc
            ).astimezone().isoformat()

        })

        self.save_accounts(accounts)

        return username

    # Registrasi user dari aplikasi desktop melalui HTTP
    def register_user(self, username, password):

        with self.lock:

            return self._add_account(
                username,
                password,
                "user"
            )

    # Pembuatan administrator pertama
    def create_first_admin(self, username, password):

        with self.lock:

            accounts = self.read_accounts()

            if any(
                account.get("role") == "admin"
                for account in accounts
            ):

                raise ValueError(
                    "Administrator sudah tersedia."
                )

            return self._add_account(
                username,
                password,
                "admin"
            )

    # Admin membuat user dari dashboard
    def create_user(self, username, password):

        return self.register_user(
            username,
            password
        )

    def has_admin(self):

        with self.lock:

            return any(
                account.get("role") == "admin"
                for account in self.read_accounts()
            )

    def authenticate(self, username, password):

        username = username.strip()

        with self.lock:

            for account in self.read_accounts():

                if (
                    account["username"].lower()
                    == username.lower()
                ):

                    if self.verify_password(
                        password,
                        account["password_hash"]
                    ):

                        return {
                            "username": account["username"],
                            "role": account["role"]
                        }

                    return None

        return None

    # Menampilkan informasi akun tanpa password hash
    def list_accounts(self):

        with self.lock:

            accounts = self.read_accounts()

            return [
                {
                    "username": account["username"],
                    "role": account["role"],
                    "created_at": account.get(
                        "created_at",
                        "-"
                    )
                }
                for account in accounts
            ]

    def delete_user(self, username):

        with self.lock:

            accounts = self.read_accounts()

            updated = [
                account
                for account in accounts
                if not (
                    account["username"].lower()
                    == username.lower()
                    and account["role"] == "user"
                )
            ]

            if len(updated) == len(accounts):
                return False

            self.save_accounts(updated)

            return True
