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

    # ==========================================
    # MESSAGE TYPE
    # ==========================================

    def get_message_type(self, message):
        """
        Menentukan tipe pesan.
        Mendukung pesan lama yang belum memiliki field type.
        """

        message_type = message.get("type")

        if message_type in ("group", "private", "announcement"):
            return message_type

        recipient = message.get("recipient")
        sender = str(message.get("sender", "")).lower()

        if sender == "admin" and recipient == "Semua":
            return "announcement"

        if recipient == "Semua":
            return "group"

        return "private"

    # ==========================================
    # ONLINE USERS
    # ==========================================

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
        now = datetime.now(timezone.utc)
        inactive = []

        for username, data in self.online_users.items():
            elapsed = (now - data["last_seen"]).total_seconds()

            if elapsed > 45:
                inactive.append(username)

        for username in inactive:
            del self.online_users[username]

    def get_online_users(self, exclude=None):
        with self.lock:
            self._remove_inactive_users()

            return [
                username
                for username in sorted(self.online_users.keys())
                if username != exclude
            ]

    def is_online(self, username):
        return username in self.get_online_users()

    # ==========================================
    # CREATE MESSAGE
    # ==========================================

    def _create_message(self, sender, recipient, text, message_type):
        if not isinstance(sender, str) or not sender.strip():
            raise ValueError("Pengirim tidak valid.")

        if not isinstance(recipient, str) or not recipient.strip():
            raise ValueError("Penerima tidak valid.")

        if not isinstance(text, str):
            raise ValueError("Pesan harus berupa teks.")

        sender = sender.strip()
        recipient = recipient.strip()
        text = text.strip()

        if not text:
            raise ValueError("Pesan tidak boleh kosong.")

        if message_type not in ("group", "private", "announcement"):
            raise ValueError("Jenis pesan tidak valid.")

        if message_type == "group" and recipient != "Semua":
            raise ValueError("Pesan grup harus ditujukan kepada Semua.")

        if message_type == "private" and recipient in ("Semua", sender):
            raise ValueError("Penerima pesan pribadi tidak valid.")

        if message_type == "announcement" and recipient != "Semua":
            raise ValueError("Pengumuman harus ditujukan kepada Semua.")

        with self.lock:
            message = {
                "id": self.next_message_id,
                "sender": sender,
                "recipient": recipient,
                "type": message_type,
                "text": text,
                "timestamp": self._now()
            }

            self.storage.add_message(message)
            self.next_message_id += 1

        return message

    # ==========================================
    # SEND GROUP / PRIVATE MESSAGE
    # ==========================================

    def send_message(self, sender, recipient, text):
        if recipient == "Semua":
            message_type = "group"
        else:
            message_type = "private"

        return self._create_message(
            sender,
            recipient,
            text,
            message_type
        )

    # ==========================================
    # SEND ADMIN ANNOUNCEMENT
    # ==========================================

    def send_announcement(self, sender, text):
        """
        Dipanggil oleh endpoint admin setelah
        backend memverifikasi role administrator.
        """

        return self._create_message(
            sender,
            "Semua",
            text,
            "announcement"
        )

    # ==========================================
    # MESSAGE VISIBILITY
    # ==========================================

    def _can_view_message(self, message, username):
        message_type = self.get_message_type(message)

        sender = message.get("sender")
        recipient = message.get("recipient")

        if message_type in ("group", "announcement"):
            return True

        if message_type == "private":
            return username in (sender, recipient)

        return False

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

            if (
                message_id > after_id
                and self._can_view_message(message, username)
            ):
                result.append(message)

        return result

    # ==========================================
    # ADMIN MESSAGE MONITORING
    # ==========================================

    def get_all_messages(self, limit=500):
        try:
            limit = max(1, min(int(limit), 5000))
        except (TypeError, ValueError):
            limit = 500

        messages = self.storage.get_messages()
        return messages[-limit:]

    # ==========================================
    # STATISTICS
    # ==========================================

    def get_stats(self):
        messages = self.storage.get_messages()

        with self.lock:
            self._remove_inactive_users()
            online_count = len(self.online_users)

        private_count = sum(
            1 for message in messages
            if self.get_message_type(message) == "private"
        )

        group_count = sum(
            1 for message in messages
            if self.get_message_type(message) == "group"
        )

        announcement_count = sum(
            1 for message in messages
            if self.get_message_type(message) == "announcement"
        )

        return {
            "online_users": online_count,
            "total_messages": len(messages),
            "private_messages": private_count,
            "group_messages": group_count,
            "announcement_messages": announcement_count
        }
