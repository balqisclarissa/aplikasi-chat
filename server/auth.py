import hashlib
import hmac
import os
import re
from datetime import datetime, timezone


class AuthManager:
    """
    Mengelola autentikasi dan akun pengguna NetTalk.

    Fitur:
    - Registrasi pengguna
    - Login pengguna
    - Hashing password menggunakan PBKDF2-SHA256
    - Pembuatan admin pertama
    - Pembuatan akun oleh admin
    - Penghapusan akun pengguna
    - Menampilkan daftar akun
    """

    HASH_ALGORITHM = "pbkdf2_sha256"
    HASH_ITERATIONS = 310_000
    SALT_LENGTH = 32

    USERNAME_PATTERN = re.compile(
        r"^[A-Za-z0-9_.-]{3,20}$"
    )

    MIN_PASSWORD_LENGTH = 8
    MAX_PASSWORD_LENGTH = 128

    def __init__(self, storage):
        self.storage = storage

    # ==========================================
    # PASSWORD MANAGEMENT
    # ==========================================

    def _hash_password(self, password):
        """
        Menghasilkan hash password menggunakan PBKDF2-SHA256.
        Setiap password menggunakan salt yang berbeda.
        """

        salt = os.urandom(self.SALT_LENGTH)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            self.HASH_ITERATIONS
        )

        return {
            "algorithm": self.HASH_ALGORITHM,
            "iterations": self.HASH_ITERATIONS,
            "salt": salt.hex(),
            "hash": password_hash.hex()
        }

    def _verify_password(self, password, stored_password):
        """
        Memeriksa password dengan data hash yang tersimpan.
        """

        try:
            if stored_password.get("algorithm") != self.HASH_ALGORITHM:
                return False

            salt = bytes.fromhex(
                stored_password["salt"]
            )

            expected_hash = bytes.fromhex(
                stored_password["hash"]
            )

            iterations = int(
                stored_password["iterations"]
            )

            if iterations <= 0:
                return False

            actual_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                iterations
            )

            return hmac.compare_digest(
                actual_hash,
                expected_hash
            )

        except (KeyError, TypeError, ValueError):
            return False

    # ==========================================
    # VALIDATION
    # ==========================================

    def _validate_username(self, username):
        if not isinstance(username, str):
            raise ValueError("Username harus berupa teks.")

        username = username.strip()

        if not self.USERNAME_PATTERN.fullmatch(username):
            raise ValueError(
                "Username harus terdiri dari 3–20 karakter "
                "dan hanya boleh menggunakan huruf, angka, "
                "titik, tanda hubung, atau garis bawah."
            )

        return username

    def _validate_password(self, password):
        if not isinstance(password, str):
            raise ValueError("Password harus berupa teks.")

        if not (
            self.MIN_PASSWORD_LENGTH
            <= len(password)
            <= self.MAX_PASSWORD_LENGTH
        ):
            raise ValueError(
                "Password harus terdiri dari 8–128 karakter."
            )

    def _find_account(self, accounts, username):
        """
        Mencari akun tanpa membedakan huruf besar dan kecil.
        """

        username_lower = username.lower()

        for account_username, account_data in accounts.items():
            if account_username.lower() == username_lower:
                return account_username, account_data

        return None, None

    def _public_account(self, username, account_data):
        """
        Mengembalikan informasi akun tanpa password hash dan salt.
        """

        return {
            "username": username,
            "role": account_data.get("role", "user"),
            "created_at": account_data.get("created_at")
        }

    def _create_account_data(self, password, role):
        password_data = self._hash_password(password)

        return {
            "password": password_data,
            "role": role,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    # ==========================================
    # ADMIN STATUS
    # ==========================================

    def has_admin(self):
        """
        Memeriksa apakah sudah terdapat akun admin.
        """

        accounts = self.storage.get_accounts()

        for account in accounts.values():
            if account.get("role") == "admin":
                return True

        return False

    # ==========================================
    # USER REGISTRATION
    # ==========================================

    def register(self, username, password, role="user"):
        """
        Membuat akun pengguna baru.

        Registrasi publik hanya diperbolehkan
        untuk role user.
        """

        username = self._validate_username(username)
        self._validate_password(password)

        if role != "user":
            raise ValueError(
                "Registrasi publik hanya diperbolehkan "
                "untuk akun pengguna."
            )

        accounts = self.storage.get_accounts()

        existing_username, _ = self._find_account(
            accounts,
            username
        )

        if existing_username is not None:
            raise ValueError(
                "Username sudah digunakan."
            )

        accounts[username] = self._create_account_data(
            password,
            "user"
        )

        self.storage.save_accounts(accounts)

        return self._public_account(
            username,
            accounts[username]
        )

    # ==========================================
    # FIRST ADMIN SETUP
    # ==========================================

    def create_first_admin(self, username, password):
        """
        Membuat akun admin pertama.

        Fungsi ini hanya dapat digunakan ketika
        belum ada akun dengan role admin.
        """

        username = self._validate_username(username)
        self._validate_password(password)

        accounts = self.storage.get_accounts()

        for account in accounts.values():
            if account.get("role") == "admin":
                raise ValueError(
                    "Admin sudah tersedia. "
                    "Pembuatan admin pertama tidak dapat dilakukan lagi."
                )

        existing_username, _ = self._find_account(
            accounts,
            username
        )

        if existing_username is not None:
            raise ValueError(
                "Username sudah digunakan."
            )

        accounts[username] = self._create_account_data(
            password,
            "admin"
        )

        self.storage.save_accounts(accounts)

        return self._public_account(
            username,
            accounts[username]
        )

    # ==========================================
    # LOGIN
    # ==========================================

    def authenticate(self, username, password):
        """
        Memverifikasi username dan password.

        Mengembalikan informasi akun jika berhasil.
        Mengembalikan None jika gagal.
        """

        if not isinstance(username, str):
            return None

        if not isinstance(password, str):
            return None

        username = username.strip()

        if not username or not password:
            return None

        accounts = self.storage.get_accounts()

        stored_username, account_data = self._find_account(
            accounts,
            username
        )

        if account_data is None:
            return None

        stored_password = account_data.get("password")

        if not isinstance(stored_password, dict):
            return None

        if not self._verify_password(
            password,
            stored_password
        ):
            return None

        return self._public_account(
            stored_username,
            account_data
        )

    # ==========================================
    # ADMIN ACCOUNT MANAGEMENT
    # ==========================================

    def create_user(self, username, password):
        """
        Membuat akun pengguna melalui dashboard admin.
        """

        username = self._validate_username(username)
        self._validate_password(password)

        accounts = self.storage.get_accounts()

        existing_username, _ = self._find_account(
            accounts,
            username
        )

        if existing_username is not None:
            raise ValueError(
                "Username sudah digunakan."
            )

        accounts[username] = self._create_account_data(
            password,
            "user"
        )

        self.storage.save_accounts(accounts)

        return self._public_account(
            username,
            accounts[username]
        )

    def delete_user(self, username):
        """
        Menghapus akun pengguna.

        Akun admin tidak dapat dihapus melalui fungsi ini.
        """

        if not isinstance(username, str):
            raise ValueError("Username tidak valid.")

        username = username.strip()

        accounts = self.storage.get_accounts()

        stored_username, account_data = self._find_account(
            accounts,
            username
        )

        if account_data is None:
            raise ValueError(
                "Akun tidak ditemukan."
            )

        if account_data.get("role") == "admin":
            raise ValueError(
                "Akun admin tidak dapat dihapus."
            )

        del accounts[stored_username]

        self.storage.save_accounts(accounts)

        return True

    def list_accounts(self):
        """
        Mengambil seluruh akun tanpa menampilkan
        password hash maupun salt.
        """

        accounts = self.storage.get_accounts()

        account_list = []

        for username, account_data in accounts.items():
            account_list.append(
                self._public_account(
                    username,
                    account_data
                )
            )

        return account_list

    # ==========================================
    # ACCOUNT INFORMATION
    # ==========================================

    def get_account(self, username):
        """
        Mengambil informasi satu akun berdasarkan username.
        """

        if not isinstance(username, str):
            return None

        accounts = self.storage.get_accounts()

        stored_username, account_data = self._find_account(
            accounts,
            username.strip()
        )

        if account_data is None:
            return None

        return self._public_account(
            stored_username,
            account_data
        )

    def is_admin(self, username):
        """
        Memeriksa apakah akun memiliki role admin.
        """

        account = self.get_account(username)

        if account is None:
            return False

        return account["role"] == "admin"