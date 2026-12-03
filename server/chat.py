import threading
from datetime import datetime, timezone


class ChatManager:
    def __init__(self, storage):
        self.storage = storage
        self.lock = threading.RLock()
        self.online_users = {}
        self.next_message_id = self._get_next_message_id()

    def _get_next_message_id(self):
        messages = self.storage.get_messages()
        highest_id = 0

        for message in messages:
            try:
                highest_id = max(highest_id, int(message.get("id", 0)))
            except (TypeError, ValueError):
                continue

        return highest_id + 1

    def _now(self):
        return datetime.now(timezone.utc).isoformat()

    # ------------------------------------------
    # ONLINE USERS
    # ------------------------------------------

    def heartbeat(self, username, token):
        if not username or not token:
            return False

        with self.lock:
            self.online_users[username] = {
                "token": token,
                "last_seen": datetime.now(timezone.utc)
            }

        return True

    def disconnect(self, username, token=None):
        with self.lock:
            current = self.online_users.get(username)

            if current is None:
                return False

            if token is not None and current["token"] != token:
                return False

            del self.online_users[username]
            return True

    def _remove_inactive_users(self):
        """Menghapus pengguna yang tidak aktif lebih dari 45 detik."""

        now = datetime.now(timezone.utc)
        inactive = []

        for username, data in self.online_users.items():
            elapsed = (now - data["last_seen"]).total_seconds()

            if elapsed > 45:
                inactive.append(username)

        for username in inactive:
            del self.online_users[username]

    def get_online_users(self, exclude=None):
        """Mengambil daftar pengguna yang sedang online."""

        with self.lock:
            self._remove_inactive_users()

            return [
                username
                for username in sorted(self.online_users.keys())
                if username != exclude
            ]

    def is_online(self, username):
        return username in self.get_online_users()

    # ------------------------------------------
    # SEND MESSAGE
    # ------------------------------------------

    def send_message(self, sender, recipient, text):
        if not isinstance(sender, str) or not sender.strip():
            raise ValueError("Pengirim tidak valid.")

        if not isinstance(recipient, str) or not recipient.strip():
            raise ValueError("Penerima tidak valid.")

        if not isinstance(text, str):
            raise ValueError("Pesan harus berupa teks.")

        text = text.strip()
        recipient = recipient.strip()

        if not text:
            raise ValueError("Pesan tidak boleh kosong.")

        if recipient == sender and recipient != "Semua":
            raise ValueError("Tidak dapat mengirim pesan kepada diri sendiri.")

        with self.lock:
            message = {
                "id": self.next_message_id,
                "sender": sender,
                "recipient": recipient,
                "text": text,
                "timestamp": self._now()
            }

            self.storage.add_message(message)
            self.next_message_id += 1

        return message

    # ------------------------------------------
    # MESSAGE VISIBILITY
    # ------------------------------------------

    def _can_view_message(self, message, username):
        sender = message.get("sender")
        recipient = message.get("recipient")

        if recipient == "Semua":
            return True

        return username in (sender, recipient)

    def get_user_history(self, username):
        messages = self.storage.get_messages()

        return [
            message
            for message in messages
            if self._can_view_message(message, username)
        ]

    def get_new_messages(self, username, after_id=0):
        try:
            after_id = int(after_id)
        except (TypeError, ValueError):
            after_id = 0

        messages = self.storage.get_messages()

        result = []

        for message in messages:
            try:
                message_id = int(message.get("id", 0))
            except (TypeError, ValueError):
                continue

            if message_id > after_id and self._can_view_message(
                message, username
            ):
                result.append(message)

        return result

    # ------------------------------------------
    # ADMIN MESSAGE MONITORING
    # ------------------------------------------

    def get_all_messages(self, limit=500):
        """Mengambil pesan untuk kebutuhan monitoring admin."""

        try:
            limit = max(1, min(int(limit), 5000))
        except (TypeError, ValueError):
            limit = 500

        messages = self.storage.get_messages()
        return messages[-limit:]

    # ------------------------------------------
    # STATISTICS
    # ------------------------------------------

    def get_stats(self):
        """Mengambil statistik penggunaan Chatting Website."""

        messages = self.storage.get_messages()

        with self.lock:
            self._remove_inactive_users()
            online_count = len(self.online_users)

        private_count = sum(
            1 for message in messages
            if message.get("recipient") != "Semua"
        )

        group_count = sum(
            1 for message in messages
            if message.get("recipient") == "Semua"
        )

        return {
            "online_users": online_count,
            "total_messages": len(messages),
            "private_messages": private_count,
            "group_messages": group_count
        }