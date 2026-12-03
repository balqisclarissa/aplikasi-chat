import json
import os
import threading


class JSONStorage:

    def __init__(self, storage_dir):

        self.storage_dir = storage_dir

        self.account_file = os.path.join(
            storage_dir,
            "accounts.json"
        )

        self.message_file = os.path.join(
            storage_dir,
            "messages.json"
        )

        self.lock = threading.RLock()

        os.makedirs(
            self.storage_dir,
            exist_ok=True
        )

        self.initialize_files()

    # ==============================================
    # INITIALIZE STORAGE
    # ==============================================

    def initialize_files(self):

        with self.lock:

            if not os.path.exists(self.account_file):

                self.write_json(
                    self.account_file,
                    {}
                )

            if not os.path.exists(self.message_file):

                self.write_json(
                    self.message_file,
                    []
                )

    # ==============================================
    # READ JSON
    # ==============================================

    def read_json(self, file_path, default=None):

        if default is None:
            default = {}

        with self.lock:

            try:

                with open(
                    file_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    data = json.load(file)

                    return data

            except (
                FileNotFoundError,
                json.JSONDecodeError,
                OSError
            ):

                return default

    # ==============================================
    # WRITE JSON
    # ==============================================

    def write_json(self, file_path, data):

        temporary_file = file_path + ".tmp"

        with self.lock:

            with open(
                temporary_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            os.replace(
                temporary_file,
                file_path
            )

    # ==============================================
    # ACCOUNT STORAGE
    # ==============================================

    def get_accounts(self):

        return self.read_json(
            self.account_file,
            {}
        )

    def save_accounts(self, accounts):

        self.write_json(
            self.account_file,
            accounts
        )

    # ==============================================
    # MESSAGE STORAGE
    # ==============================================

    def get_messages(self):

        return self.read_json(
            self.message_file,
            []
        )

    def save_messages(self, messages):

        self.write_json(
            self.message_file,
            messages
        )

    # ==============================================
    # ADD MESSAGE
    # ==============================================

    def add_message(self, message):

        with self.lock:

            messages = self.get_messages()

            messages.append(message)

            if len(messages) > 5000:

                messages = messages[-5000:]

            self.save_messages(messages)

            return message

    # ==============================================
    # GET MESSAGE COUNT
    # ==============================================

    def get_message_count(self):

        messages = self.get_messages()

        return len(messages)