import tkinter as tk
from tkinter import ttk, messagebox

import socket
import threading
import json
import urllib.request
import urllib.error

from datetime import datetime


# =====================================================
# KONFIGURASI TAMPILAN
# =====================================================

COLORS = {
    "navy": "#14233B",
    "navy_light": "#213652",
    "blue": "#326BE8",
    "blue_hover": "#2456C5",
    "background": "#F3F5F9",
    "white": "#FFFFFF",
    "text": "#1C2738",
    "muted": "#8994A5",
    "border": "#E4E8EF",
    "green": "#26A879",
    "red": "#D95362",
    "bubble_me": "#E6EEFF",
    "bubble_other": "#FFFFFF",
    "sidebar_text": "#DCE5F2"
}

FONT = "Segoe UI"


class NetTalkApp:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "NetTalk | Messaging Application"
        )

        self.root.geometry("1120x720")
        self.root.minsize(900, 600)

        self.root.configure(
            bg=COLORS["background"]
        )

        self.socket = None
        self.reader = None

        self.username = None
        self.role = None

        self.server_host = "127.0.0.1"
        self.tcp_port = 9900
        self.http_port = 8000

        self.send_lock = threading.Lock()
        self.receiver_thread = None

        # Penanda untuk membedakan koneksi lama dan baru.
        self.connection_id = 0

        self.closing = False

        self.online_users = []
        self.unread_count = 0

        self.recipient_var = tk.StringVar(
            value="Semua"
        )

        self.message_var = tk.StringVar()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

        self.setup_style()
        self.show_login()

    # =================================================
    # STYLE
    # =================================================

    def setup_style(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "NetTalk.TCombobox",
            fieldbackground=COLORS["white"],
            background=COLORS["white"],
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            padding=8
        )

    def clear_window(self):

        for widget in self.root.winfo_children():
            widget.destroy()

    def make_button(
        self,
        parent,
        text,
        command,
        background=None,
        foreground="white",
        width=None
    ):

        options = {
            "text": text,
            "command": command,
            "bg": background or COLORS["blue"],
            "fg": foreground,
            "activebackground": COLORS["blue_hover"],
            "activeforeground": "white",
            "relief": "flat",
            "bd": 0,
            "cursor": "hand2",
            "font": (FONT, 10, "bold"),
            "padx": 15,
            "pady": 11
        }

        if width:
            options["width"] = width

        return tk.Button(parent, **options)

    # =================================================
    # AUTH BACKGROUND
    # =================================================

    def auth_layout(self, title, subtitle):

        self.clear_window()

        wrapper = tk.Frame(
            self.root,
            bg=COLORS["background"]
        )

        wrapper.pack(
            fill="both",
            expand=True,
            padx=35,
            pady=35
        )

        wrapper.columnconfigure(0, weight=1)
        wrapper.columnconfigure(1, weight=1)

        # Bagian kiri
        left = tk.Frame(
            wrapper,
            bg=COLORS["navy"]
        )

        left.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        left.columnconfigure(0, weight=1)

        brand = tk.Frame(
            left,
            bg=COLORS["navy"]
        )

        brand.pack(
            anchor="w",
            padx=38,
            pady=(40, 0)
        )

        tk.Label(
            brand,
            text="NETTALK",
            bg=COLORS["navy"],
            fg="white",
            font=(FONT, 23, "bold")
        ).pack(anchor="w")

        tk.Label(
            brand,
            text="MESSAGING PLATFORM",
            bg=COLORS["navy"],
            fg="#9EB3CF",
            font=(FONT, 8, "bold")
        ).pack(
            anchor="w",
            pady=(4, 0)
        )

        tk.Label(
            left,
            text="Communication\nmade simpler.",
            bg=COLORS["navy"],
            fg="white",
            font=(FONT, 27, "bold"),
            justify="left"
        ).pack(
            anchor="w",
            padx=38,
            pady=(80, 15)
        )

        tk.Label(
            left,
            text=(
                "A shared space for conversations, "
                "ideas, and collaboration."
            ),
            bg=COLORS["navy"],
            fg="#B7C5D8",
            font=(FONT, 11),
            justify="left",
            wraplength=340
        ).pack(
            anchor="w",
            padx=38
        )

        info = tk.Frame(
            left,
            bg=COLORS["navy_light"]
        )

        info.pack(
            side="bottom",
            fill="x",
            padx=30,
            pady=30
        )

        tk.Label(
            info,
            text="PRIVATE CONVERSATIONS",
            bg=COLORS["navy_light"],
            fg="#AFC2DE",
            font=(FONT, 9, "bold")
        ).pack(
            anchor="w",
            padx=17,
            pady=(15, 5)
        )

        tk.Label(
            info,
            text=(
                "Connect with people on your "
                "local network."
            ),
            bg=COLORS["navy_light"],
            fg="white",
            font=(FONT, 10),
            wraplength=300
        ).pack(
            anchor="w",
            padx=17,
            pady=(0, 15)
        )

        # Bagian kanan
        right = tk.Frame(
            wrapper,
            bg=COLORS["white"]
        )

        right.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        right.columnconfigure(0, weight=1)

        return right

    def make_field(
        self,
        parent,
        label,
        show=None,
        default=""
    ):

        container = tk.Frame(
            parent,
            bg=COLORS["white"]
        )

        container.pack(
            fill="x",
            pady=(0, 16)
        )

        tk.Label(
            container,
            text=label,
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=(FONT, 9, "bold")
        ).pack(
            anchor="w",
            pady=(0, 7)
        )

        entry = tk.Entry(
            container,
            bg="#F9FAFC",
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            font=(FONT, 10),
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["blue"],
            show=show
        )

        entry.pack(
            fill="x",
            ipady=12
        )

        if default:
            entry.insert(0, default)

        return entry

    # =================================================
    # LOGIN PAGE
    # =================================================

    def show_login(self, username=""):

        right = self.auth_layout(
            "Welcome back",
            "Login to your account."
        )

        form = tk.Frame(
            right,
            bg=COLORS["white"],
            width=360
        )

        form.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            relwidth=0.78
        )

        tk.Label(
            form,
            text="Sign in",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=(FONT, 23, "bold")
        ).pack(anchor="w")

        tk.Label(
            form,
            text="Enter your account details to continue.",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=(FONT, 9)
        ).pack(
            anchor="w",
            pady=(7, 28)
        )

        self.login_host = self.make_field(
            form,
            "SERVER ADDRESS",
            default=self.server_host
        )

        self.login_username = self.make_field(
            form,
            "USERNAME",
            default=username
        )

        self.login_password = self.make_field(
            form,
            "PASSWORD",
            show="•"
        )

        button = self.make_button(
            form,
            "Sign in",
            self.login
        )

        button.pack(
            fill="x",
            pady=(5, 10)
        )

        tk.Label(
            form,
            text="Don't have an account?",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=(FONT, 9)
        ).pack(
            pady=(15, 4)
        )

        register_button = tk.Button(
            form,
            text="Create an account",
            command=self.show_register,
            bg=COLORS["white"],
            fg=COLORS["blue"],
            activebackground=COLORS["white"],
            activeforeground=COLORS["blue_hover"],
            relief="flat",
            bd=0,
            cursor="hand2",
            font=(FONT, 10, "bold")
        )

        register_button.pack()

        self.login_username.focus_set()

        self.login_password.bind(
            "<Return>",
            lambda event: self.login()
        )

    # =================================================
    # REGISTER PAGE
    # =================================================

    def show_register(self):

        right = self.auth_layout(
            "Create account",
            "Register your NetTalk account."
        )

        form = tk.Frame(
            right,
            bg=COLORS["white"]
        )

        form.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
            relwidth=0.78
        )

        tk.Label(
            form,
            text="Create your account",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=(FONT, 21, "bold")
        ).pack(anchor="w")

        tk.Label(
            form,
            text="Join your workspace and start chatting.",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=(FONT, 9)
        ).pack(
            anchor="w",
            pady=(7, 25)
        )

        self.register_host = self.make_field(
            form,
            "SERVER ADDRESS",
            default=self.server_host
        )

        self.register_username = self.make_field(
            form,
            "USERNAME"
        )

        self.register_password = self.make_field(
            form,
            "PASSWORD",
            show="•"
        )

        self.register_confirm = self.make_field(
            form,
            "CONFIRM PASSWORD",
            show="•"
        )

        self.register_error = tk.Label(
            form,
            text="",
            bg=COLORS["white"],
            fg=COLORS["red"],
            font=(FONT, 9),
            wraplength=320
        )

        self.register_error.pack(
            anchor="w",
            pady=5
        )

        self.make_button(
            form,
            "Create account",
            self.register
        ).pack(
            fill="x",
            pady=(8, 10)
        )

        back = tk.Button(
            form,
            text="Back to login",
            command=self.show_login,
            bg=COLORS["white"],
            fg=COLORS["blue"],
            relief="flat",
            cursor="hand2",
            font=(FONT, 9, "bold")
        )

        back.pack(pady=10)

    # =================================================
    # HTTP REQUEST REGISTRATION
    # =================================================

    def http_request(self, host, path, payload):

        url = (
            f"http://{host}:{self.http_port}{path}"
        )

        body = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        try:

            with urllib.request.urlopen(
                request,
                timeout=10
            ) as response:

                return json.loads(
                    response.read().decode("utf-8")
                )

        except urllib.error.HTTPError as error:

            try:
                data = json.loads(
                    error.read().decode("utf-8")
                )

                raise ValueError(
                    data.get("error", "Permintaan gagal.")
                ) from error

            except json.JSONDecodeError:
                raise ValueError(
                    f"HTTP Error {error.code}"
                ) from error

        except urllib.error.URLError as error:

            raise ConnectionError(
                f"Tidak dapat menghubungi server: {error.reason}"
            ) from error

    # =================================================
    # REGISTER ACTION
    # =================================================

    def register(self):

        username = self.register_username.get().strip()
        password = self.register_password.get()
        confirm = self.register_confirm.get()
        host = self.register_host.get().strip()

        if not username or not password or not confirm or not host:

            self.register_error.config(
                text="Semua kolom wajib diisi."
            )

            return

        if password != confirm:

            self.register_error.config(
                text="Konfirmasi password tidak cocok."
            )

            return

        try:

            self.register_error.config(
                text="Mendaftarkan akun...",
                fg=COLORS["muted"]
            )

            result = self.http_request(
                host,
                "/api/register",
                {
                    "username": username,
                    "password": password
                }
            )

            messagebox.showinfo(
                "Registrasi Berhasil",
                result.get(
                    "message",
                    "Akun berhasil dibuat."
                )
            )

            self.server_host = host
            self.show_login(username)

        except (ValueError, ConnectionError) as error:

            self.register_error.config(
                text=str(error),
                fg=COLORS["red"]
            )

    # =================================================
    # LOGIN ACTION
    # =================================================

    def login(self):

        username = self.login_username.get().strip()
        password = self.login_password.get()
        host = self.login_host.get().strip()

        if not username or not password or not host:

            messagebox.showwarning(
                "Data Belum Lengkap",
                "Username, password, dan server address wajib diisi."
            )

            return

        sock = None
        reader = None

        try:

            sock = socket.create_connection(
                (host, self.tcp_port),
                timeout=10
            )

            login_data = {
                "type": "login",
                "username": username,
                "password": password
            }

            payload = (
                json.dumps(login_data, ensure_ascii=False) + "\n"
            ).encode("utf-8")

            sock.sendall(payload)

            reader = sock.makefile(
                "r",
                encoding="utf-8",
                newline="\n"
            )

            response_line = reader.readline()

            if not response_line:
                raise ConnectionError("Server menutup koneksi.")

            response = json.loads(response_line)

            if not isinstance(response, dict):
                raise ValueError("Respons server tidak valid.")

            if response.get("type") != "welcome":

                raise ValueError(
                    response.get("text", "Login gagal.")
                )

            if response.get("role") != "user":

                raise ValueError(
                    "Akun tidak memiliki akses User."
                )

            # Koneksi yang berhasil akan dipakai receiver thread.
            sock.settimeout(None)

            self.connection_id += 1
            current_connection_id = self.connection_id

            self.socket = sock
            self.reader = reader

            self.username = response.get(
                "username",
                username
            )

            self.role = response.get("role")
            self.server_host = host

            self.closing = False
            self.unread_count = 0
            self.online_users = []

            self.recipient_var.set("Semua")
            self.message_var.set("")

            self.build_chat(response)

            self.receiver_thread = threading.Thread(
                target=self.receive_loop,
                args=(sock, reader, current_connection_id),
                daemon=True
            )

            self.receiver_thread.start()

            # Socket dan reader sekarang dikelola aplikasi.
            sock = None
            reader = None

        except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:

            if reader is not None:
                try:
                    reader.close()
                except (OSError, ValueError):
                    pass

            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass

            messagebox.showerror(
                "Login Gagal",
                str(error)
            )

    # =================================================
    # CHAT PAGE
    # =================================================

    def build_chat(self, welcome):

        self.clear_window()

        self.root.configure(
            bg=COLORS["background"]
        )

        # Header utama
        header = tk.Frame(
            self.root,
            bg=COLORS["white"],
            height=76
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        brand = tk.Frame(
            header,
            bg=COLORS["white"]
        )

        brand.pack(
            side="left",
            padx=25,
            pady=12
        )

        tk.Label(
            brand,
            text="NETTALK",
            bg=COLORS["white"],
            fg=COLORS["navy"],
            font=(FONT, 19, "bold")
        ).pack(anchor="w")

        tk.Label(
            brand,
            text="MESSAGING WORKSPACE",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=(FONT, 7, "bold")
        ).pack(anchor="w")

        self.header_status = tk.Label(
            header,
            text="● Connected",
            bg=COLORS["white"],
            fg=COLORS["green"],
            font=(FONT, 9, "bold")
        )

        self.header_status.pack(
            side="right",
            padx=25
        )

        # Area utama
        body = tk.Frame(
            self.root,
            bg=COLORS["background"]
        )

        body.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=18
        )

        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # Sidebar
        sidebar = tk.Frame(
            body,
            bg=COLORS["navy"],
            width=235
        )

        sidebar.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 14)
        )

        sidebar.grid_propagate(False)

        tk.Label(
            sidebar,
            text="YOUR ACCOUNT",
            bg=COLORS["navy"],
            fg="#9EB3CF",
            font=(FONT, 8, "bold")
        ).pack(
            anchor="w",
            padx=18,
            pady=(20, 5)
        )

        tk.Label(
            sidebar,
            text=self.username,
            bg=COLORS["navy"],
            fg="white",
            font=(FONT, 14, "bold")
        ).pack(
            anchor="w",
            padx=18
        )

        tk.Label(
            sidebar,
            text="USER ACCOUNT",
            bg=COLORS["navy"],
            fg="#8EACD3",
            font=(FONT, 8, "bold")
        ).pack(
            anchor="w",
            padx=18,
            pady=(4, 22)
        )

        divider = tk.Frame(
            sidebar,
            bg=COLORS["navy_light"],
            height=1
        )

        divider.pack(
            fill="x",
            padx=15,
            pady=(0, 17)
        )

        tk.Label(
            sidebar,
            text="CONVERSATIONS",
            bg=COLORS["navy"],
            fg="#9EB3CF",
            font=(FONT, 8, "bold")
        ).pack(
            anchor="w",
            padx=18,
            pady=(0, 11)
        )

        # Pilihan broadcast
        self.make_button(
            sidebar,
            "All members",
            lambda: self.select_recipient("Semua"),
            background=COLORS["navy_light"]
        ).pack(
            fill="x",
            padx=13,
            pady=3
        )

        tk.Label(
            sidebar,
            text="ONLINE MEMBERS",
            bg=COLORS["navy"],
            fg="#9EB3CF",
            font=(FONT, 8, "bold")
        ).pack(
            anchor="w",
            padx=18,
            pady=(25, 10)
        )

        self.online_frame = tk.Frame(
            sidebar,
            bg=COLORS["navy"]
        )

        self.online_frame.pack(
            fill="both",
            expand=True,
            padx=12
        )

        # Tombol logout
        logout = tk.Button(
            sidebar,
            text="Sign out",
            command=self.logout,
            bg=COLORS["navy"],
            fg="#F1AAB0",
            activebackground=COLORS["navy_light"],
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            font=(FONT, 10, "bold")
        )

        logout.pack(
            fill="x",
            padx=16,
            pady=17
        )

        # Area percakapan
        chat_panel = tk.Frame(
            body,
            bg=COLORS["white"]
        )

        chat_panel.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        chat_panel.grid_rowconfigure(1, weight=1)
        chat_panel.grid_columnconfigure(0, weight=1)

        # Header chat
        chat_header = tk.Frame(
            chat_panel,
            bg=COLORS["white"],
            height=75
        )

        chat_header.grid(
            row=0,
            column=0,
            sticky="ew"
        )

        chat_header.grid_propagate(False)

        header_inner = tk.Frame(
            chat_header,
            bg=COLORS["white"]
        )

        header_inner.pack(
            fill="both",
            expand=True,
            padx=20
        )

        heading = tk.Frame(
            header_inner,
            bg=COLORS["white"]
        )

        heading.pack(
            side="left",
            fill="y",
            pady=14
        )

        tk.Label(
            heading,
            text="Messages",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=(FONT, 14, "bold")
        ).pack(anchor="w")

        tk.Label(
            heading,
            text="Choose a recipient to start chatting",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=(FONT, 8)
        ).pack(
            anchor="w",
            pady=(3, 0)
        )

        self.recipient_box = ttk.Combobox(
            header_inner,
            textvariable=self.recipient_var,
            values=["Semua"],
            state="readonly",
            width=19,
            style="NetTalk.TCombobox"
        )

        self.recipient_box.pack(
            side="right",
            pady=19
        )

        self.recipient_box.bind(
            "<<ComboboxSelected>>",
            self.on_recipient_change
        )

        # Area pesan yang dapat di-scroll
        messages_area = tk.Frame(
            chat_panel,
            bg=COLORS["background"]
        )

        messages_area.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        messages_area.grid_rowconfigure(0, weight=1)
        messages_area.grid_columnconfigure(0, weight=1)

        self.messages_canvas = tk.Canvas(
            messages_area,
            bg=COLORS["background"],
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            messages_area,
            orient="vertical",
            command=self.messages_canvas.yview
        )

        self.messages_canvas.configure(
            yscrollcommand=scrollbar.set
        )

        self.messages_canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(12, 0),
            pady=12
        )

        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
            padx=(0, 5),
            pady=12
        )

        self.messages_frame = tk.Frame(
            self.messages_canvas,
            bg=COLORS["background"]
        )

        self.canvas_window = (
            self.messages_canvas.create_window(
                (0, 0),
                window=self.messages_frame,
                anchor="nw"
            )
        )

        self.messages_frame.bind(
            "<Configure>",
            self.update_scroll_region
        )

        self.messages_canvas.bind(
            "<Configure>",
            self.resize_messages_frame
        )

        # Input pesan
        input_panel = tk.Frame(
            chat_panel,
            bg=COLORS["white"],
            height=85
        )

        input_panel.grid(
            row=2,
            column=0,
            sticky="ew"
        )

        input_panel.grid_propagate(False)

        input_inner = tk.Frame(
            input_panel,
            bg=COLORS["white"]
        )

        input_inner.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15
        )

        self.message_entry = tk.Entry(
            input_inner,
            textvariable=self.message_var,
            bg="#F4F6FA",
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat",
            font=(FONT, 10)
        )

        self.message_entry.pack(
            side="left",
            fill="both",
            expand=True,
            ipady=10,
            padx=(0, 10)
        )

        self.message_entry.bind(
            "<Return>",
            self.send_message
        )

        self.make_button(
            input_inner,
            "Send",
            self.send_message
        ).pack(
            side="right",
            fill="y"
        )

        # Status notification
        self.notification_label = tk.Label(
            self.root,
            text="Connected to NetTalk server",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=(FONT, 8)
        )

        self.notification_label.pack(
            fill="x",
            padx=25,
            pady=(0, 8)
        )

        self.update_online_users(
            welcome.get("users", [])
        )

        self.message_entry.focus_set()

    # =================================================
    # CHAT DISPLAY
    # =================================================

    def update_scroll_region(self, event=None):

        self.messages_canvas.configure(
            scrollregion=self.messages_canvas.bbox("all")
        )

        self.messages_canvas.yview_moveto(1.0)

    def resize_messages_frame(self, event):

        self.messages_canvas.itemconfigure(
            self.canvas_window,
            width=event.width
        )

    def add_system_message(self, text):

        row = tk.Frame(
            self.messages_frame,
            bg=COLORS["background"]
        )

        row.pack(
            fill="x",
            pady=9
        )

        tk.Label(
            row,
            text=text,
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=(FONT, 8)
        ).pack()

        self.update_scroll_region()

    def add_message_bubble(self, message):

        sender = message.get("sender", "Unknown")
        recipient = message.get("recipient", "Semua")
        text = message.get("text", "")
        timestamp = message.get("timestamp", "")

        is_mine = (
            sender.lower() == self.username.lower()
        )

        row = tk.Frame(
            self.messages_frame,
            bg=COLORS["background"]
        )

        row.pack(
            fill="x",
            padx=14,
            pady=6
        )

        if is_mine:

            row.columnconfigure(0, weight=1)

            anchor = "e"
            bubble_color = COLORS["bubble_me"]
            display_name = "You"

        else:

            row.columnconfigure(1, weight=1)

            anchor = "w"

            if sender == "Admin Web":
                bubble_color = "#FFF2DE"
            else:
                bubble_color = COLORS["bubble_other"]

            display_name = sender

        bubble = tk.Frame(
            row,
            bg=bubble_color,
            padx=13,
            pady=10
        )

        column = 1 if is_mine else 0

        bubble.grid(
            row=0,
            column=column,
            sticky=anchor
        )

        if recipient.lower() == "semua":

            destination = "To: Everyone"

        elif is_mine:

            destination = f"To: {recipient}"

        else:

            destination = "Private message"

        top = tk.Frame(
            bubble,
            bg=bubble_color
        )

        top.pack(
            anchor="w",
            fill="x"
        )

        tk.Label(
            top,
            text=display_name,
            bg=bubble_color,
            fg=COLORS["blue"] if is_mine else COLORS["navy"],
            font=(FONT, 9, "bold")
        ).pack(side="left")

        tk.Label(
            top,
            text=destination,
            bg=bubble_color,
            fg=COLORS["muted"],
            font=(FONT, 7)
        ).pack(
            side="left",
            padx=8
        )

        tk.Label(
            bubble,
            text=text,
            bg=bubble_color,
            fg=COLORS["text"],
            font=(FONT, 10),
            justify="left",
            wraplength=480
        ).pack(
            anchor="w",
            pady=(7, 5)
        )

        try:

            time_label = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            ).astimezone().strftime("%H:%M")

        except (ValueError, TypeError):

            time_label = datetime.now().strftime("%H:%M")

        tk.Label(
            bubble,
            text=time_label,
            bg=bubble_color,
            fg=COLORS["muted"],
            font=(FONT, 7)
        ).pack(anchor="e")

        self.update_scroll_region()

    # =================================================
    # ONLINE USERS
    # =================================================

    def update_online_users(self, users):

        self.online_users = users

        for widget in self.online_frame.winfo_children():
            widget.destroy()

        for username in users:

            if username == self.username:
                continue

            button = tk.Button(
                self.online_frame,
                text=f"●  {username}",
                command=lambda name=username: (
                    self.select_recipient(name)
                ),
                bg=COLORS["navy"],
                fg=COLORS["sidebar_text"],
                activebackground=COLORS["navy_light"],
                activeforeground="white",
                anchor="w",
                bd=0,
                relief="flat",
                cursor="hand2",
                font=(FONT, 9),
                padx=9,
                pady=10
            )

            button.pack(
                fill="x",
                pady=2
            )

        values = [
            "Semua"
        ] + [
            name
            for name in users
            if name != self.username
        ]

        self.recipient_box["values"] = values

        if self.recipient_var.get() not in values:
            self.recipient_var.set("Semua")

        count = len([
            name
            for name in users
            if name != self.username
        ])

        self.header_status.config(
            text=f"● Connected · {count} other users"
        )

    def select_recipient(self, username):

        self.recipient_var.set(username)

        self.notification_label.config(
            text=f"Conversation target: {username}"
        )

    def on_recipient_change(self, event=None):

        username = self.recipient_var.get()

        self.notification_label.config(
            text=f"Conversation target: {username}"
        )

    # =================================================
    # SEND MESSAGE
    # =================================================

    def send_message(self, event=None):

        text = self.message_var.get().strip()

        if not text:
            return "break"

        if not self.socket:
            return "break"

        recipient = self.recipient_var.get()

        try:

            with self.send_lock:

                send_json = (
                    json.dumps({

                        "type": "message",

                        "recipient": recipient,

                        "text": text

                    }, ensure_ascii=False) + "\n"
                ).encode("utf-8")

                self.socket.sendall(send_json)

            self.message_var.set("")

            self.notification_label.config(
                text=f"Message sent to {recipient}"
            )

        except OSError:

            messagebox.showerror(
                "Connection Error",
                "Tidak dapat mengirim pesan. "
                "Koneksi ke server terputus."
            )

        return "break"

    # =================================================
    # RECEIVE MESSAGES
    # =================================================

    def receive_loop(self, sock, reader, connection_id):

        try:

            for line in reader:

                if not line:
                    break

                try:
                    event = json.loads(line)

                except json.JSONDecodeError:
                    continue

                if not isinstance(event, dict):
                    continue

                # Update Tkinter harus dijalankan di main thread.
                try:

                    self.root.after(
                        0,
                        self.handle_server_event,
                        event,
                        connection_id
                    )

                except tk.TclError:
                    return

        except (OSError, ConnectionError, ValueError):
            pass

        finally:

            # Callback dari koneksi lama akan diabaikan berdasarkan ID.
            try:

                self.root.after(
                    0,
                    self.handle_disconnect,
                    connection_id
                )

            except tk.TclError:
                pass

    def handle_server_event(self, event, connection_id):

        # Abaikan pesan dari koneksi yang sudah ditutup atau diganti.
        if connection_id != self.connection_id or self.socket is None:
            return

        event_type = event.get("type")

        if event_type == "chat":

            message = event.get("message", {})

            if not isinstance(message, dict):
                return

            self.add_message_bubble(message)

            sender = message.get("sender", "")

            if sender != self.username:

                self.unread_count += 1

                self.notification_label.config(
                    text=(
                        f"New message from {sender} "
                        f"· {self.unread_count} unread"
                    ),
                    fg=COLORS["blue"]
                )

        elif event_type == "history":

            messages = event.get("messages", [])

            if isinstance(messages, list):

                for message in messages:

                    if isinstance(message, dict):
                        self.add_message_bubble(message)

        elif event_type == "system":

            self.add_system_message(
                event.get("text", "")
            )

        elif event_type == "users":

            users = event.get("users", [])

            if isinstance(users, list):
                self.update_online_users(users)

        elif event_type == "error":

            self.notification_label.config(
                text=event.get("text", "Error"),
                fg=COLORS["red"]
            )

    # =================================================
    # DISCONNECT / LOGOUT
    # =================================================

    def handle_disconnect(self, connection_id):

        # Pastikan yang terputus adalah koneksi yang masih aktif.
        if connection_id != self.connection_id:
            return

        if self.socket is None or self.closing:
            return

        saved_username = self.username or ""

        old_socket = self.socket
        old_reader = self.reader

        # Invalidasi thread dan callback lama.
        self.connection_id += 1

        self.socket = None
        self.reader = None

        self.closing = True

        self.username = None
        self.role = None

        self.online_users = []
        self.unread_count = 0

        if old_reader is not None:

            try:
                old_reader.close()

            except (OSError, ValueError):
                pass

        if old_socket is not None:

            try:
                old_socket.close()

            except OSError:
                pass

        messagebox.showwarning(
            "Disconnected",
            "Koneksi dengan server terputus. "
            "Silakan login kembali."
        )

        self.show_login(saved_username)

    def logout(self):

        if not messagebox.askyesno(
            "Sign out",
            "Apakah kamu yakin ingin keluar dari NetTalk?"
        ):
            return

        # Simpan username sebelum disconnect menghapus data pengguna.
        saved_username = self.username or ""

        self.disconnect()

        self.show_login(saved_username)

    def disconnect(self):

        old_socket = self.socket
        old_reader = self.reader

        # Naikkan ID agar event dari koneksi lama tidak diproses.
        self.connection_id += 1

        self.socket = None
        self.reader = None

        self.closing = True

        if old_socket is not None:

            try:

                with self.send_lock:

                    quit_data = (
                        json.dumps({
                            "type": "quit"
                        }) + "\n"
                    ).encode("utf-8")

                    old_socket.sendall(quit_data)

            except OSError:
                pass

            # Membantu membangunkan thread yang sedang menunggu data.
            try:
                old_socket.shutdown(socket.SHUT_RDWR)

            except OSError:
                pass

        if old_reader is not None:

            try:
                old_reader.close()

            except (OSError, ValueError):
                pass

        if old_socket is not None:

            try:
                old_socket.close()

            except OSError:
                pass

        self.username = None
        self.role = None

        self.online_users = []
        self.unread_count = 0

    def close_application(self):

        self.disconnect()
        self.root.destroy()


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = NetTalkApp(root)

    root.mainloop()