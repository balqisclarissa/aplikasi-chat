
import json
import threading

from pathlib import Path


class MessageStore:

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

    def read_messages(self):

        try:

            data = json.loads(
                self.file_path.read_text(
                    encoding="utf-8"
                )
            )

            return data if isinstance(data, list) else []

        except (OSError, json.JSONDecodeError):
            return []

    def add(self, message):

        with self.lock:

            messages = self.read_messages()

            messages.append(message)

            # Membatasi penyimpanan maksimal 5000 pesan
            messages = messages[-5000:]

            temp_file = self.file_path.with_suffix(".tmp")

            temp_file.write_text(
                json.dumps(
                    messages,
                    ensure_ascii=False,
                    indent=4
                ),
                encoding="utf-8"
            )

            temp_file.replace(self.file_path)

    def recent(self, limit=50):

        with self.lock:

            messages = self.read_messages()

            limit = max(1, min(limit, 500))

            return messages[-limit:][::-1]

    def count(self):

        with self.lock:
            return len(self.read_messages())
