
document.addEventListener("DOMContentLoaded", () => {

    const $ = (selector) => document.querySelector(selector);

    let refreshing = false;

    // Request ke server
    async function api(url, options = {}) {

        const response = await fetch(url, {

            credentials: "same-origin",

            ...options

        });

        const data = await response.json();

        if (response.status === 401) {

            window.location.replace("/login");

            throw new Error("Session berakhir. Silakan login kembali.");

        }

        if (!response.ok) {

            throw new Error(
                data.error || "Request gagal."
            );

        }

        return data;
    }


    // Tanggal dashboard
    function showDate() {

        $("#currentDate").textContent =
            new Date().toLocaleDateString(
                "id-ID",
                {
                    weekday: "long",
                    day: "numeric",
                    month: "long",
                    year: "numeric"
                }
            );

    }


    // Status hasil operasi
    function showResult(element, message, success) {

        element.textContent = message;

        element.className = success
            ? "form-result success-message"
            : "form-result error-message";
    }


    // Menampilkan akun
    function renderAccounts(accounts) {

        const body = $("#accountsBody");

        body.replaceChildren();

        $("#totalAccounts").textContent =
            accounts.length;

        if (accounts.length === 0) {

            const row = document.createElement("tr");

            const cell = document.createElement("td");

            cell.colSpan = 4;

            cell.textContent = "No accounts found.";

            row.append(cell);

            body.append(row);

            return;
        }

        accounts.forEach(account => {

            const row = document.createElement("tr");

            const username = document.createElement("td");

            username.textContent = account.username;

            const role = document.createElement("td");

            role.textContent = account.role.toUpperCase();

            role.className = "role-" + account.role;

            const created = document.createElement("td");

            const date = new Date(account.created_at);

            created.textContent =
                Number.isNaN(date.getTime())
                ? "-"
                : date.toLocaleDateString("id-ID");

            const action = document.createElement("td");

            if (account.role === "user") {

                const button = document.createElement("button");

                button.type = "button";

                button.className = "delete-button";

                button.dataset.username = account.username;

                button.textContent = "Remove";

                action.append(button);

            } else {

                const protectedLabel = document.createElement("span");

                protectedLabel.className = "protected-label";

                protectedLabel.textContent = "Protected";

                action.append(protectedLabel);

            }

            row.append(
                username,
                role,
                created,
                action
            );

            body.append(row);

        });

    }


    // Menampilkan user online
    function renderUsers(users) {

        const container = $("#usersList");

        container.replaceChildren();

        if (users.length === 0) {

            const empty = document.createElement("p");

            empty.className = "empty-state";

            empty.textContent = "No users connected.";

            container.append(empty);

            return;
        }

        users.forEach(username => {

            const item = document.createElement("div");

            item.className = "online-item";

            const indicator = document.createElement("span");

            indicator.className = "online-dot";

            const name = document.createElement("strong");

            name.textContent = username;

            const status = document.createElement("span");

            status.textContent = "Online";

            item.append(
                indicator,
                name,
                status
            );

            container.append(item);

        });

    }


    // Menampilkan riwayat pesan
    function renderMessages(messages) {

        const body = $("#messagesBody");

        body.replaceChildren();

        if (messages.length === 0) {

            const row = document.createElement("tr");

            const cell = document.createElement("td");

            cell.colSpan = 4;

            cell.textContent = "No messages available.";

            row.append(cell);

            body.append(row);

            return;
        }

        messages.forEach(message => {

            const row = document.createElement("tr");

            const sender = document.createElement("td");

            sender.textContent = message.sender || "-";

            const recipient = document.createElement("td");

            recipient.textContent = message.recipient || "-";

            const content = document.createElement("td");

            content.textContent = message.text || "";

            const time = document.createElement("td");

            const date = new Date(message.timestamp);

            time.textContent =
                Number.isNaN(date.getTime())
                ? "-"
                : date.toLocaleString("id-ID");

            row.append(
                sender,
                recipient,
                content,
                time
            );

            body.append(row);

        });

    }


    // Memuat data dashboard
    async function refreshDashboard() {

        if (refreshing) return;

        refreshing = true;

        try {

            const [
                status,
                users,
                messages,
                accounts
            ] = await Promise.all([

                api("/api/status"),

                api("/api/users"),

                api("/api/messages"),

                api("/api/accounts")

            ]);

            $("#adminName").textContent =
                status.admin || "Administrator";

            $("#totalMessages").textContent =
                status.total_messages;

            $("#onlineUsers").textContent =
                status.online_users;

            $("#serverStatus").textContent =
                "Online";

            renderUsers(users.users);

            renderMessages(messages.messages);

            renderAccounts(accounts.accounts);

        } catch (error) {

            console.error(error);

            $("#serverStatus").textContent =
                "Unavailable";

        } finally {

            refreshing = false;

        }

    }


    // Membuat akun user
    $("#accountForm").addEventListener(
        "submit",
        async (event) => {

            event.preventDefault();

            const username =
                $("#newUsername").value.trim();

            const password =
                $("#newPassword").value;

            const button =
                $("#createAccountButton");

            const result =
                $("#accountResult");

            button.disabled = true;

            button.textContent = "Creating...";

            try {

                const data = await api(
                    "/api/accounts",
                    {

                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            username,
                            password
                        })

                    }
                );

                showResult(
                    result,
                    data.message,
                    true
                );

                $("#accountForm").reset();

                await refreshDashboard();

            } catch (error) {

                showResult(
                    result,
                    error.message,
                    false
                );

            } finally {

                button.disabled = false;

                button.textContent = "Create user";

            }

        }
    );


    // Hapus akun user
    $("#accountsBody").addEventListener(
        "click",
        async (event) => {

            const button = event.target.closest(
                ".delete-button"
            );

            if (!button) return;

            const username = button.dataset.username;

            const confirmed = confirm(
                `Remove user account "${username}"?`
            );

            if (!confirmed) return;

            button.disabled = true;

            try {

                const data = await api(
                    `/api/accounts/${encodeURIComponent(username)}`,
                    {
                        method: "DELETE"
                    }
                );

                showResult(
                    $("#accountResult"),
                    data.message,
                    true
                );

                await refreshDashboard();

            } catch (error) {

                showResult(
                    $("#accountResult"),
                    error.message,
                    false
                );

                button.disabled = false;

            }

        }
    );


    // Mengirim pengumuman
    $("#broadcastForm").addEventListener(
        "submit",
        async (event) => {

            event.preventDefault();

            const message =
                $("#announcement").value.trim();

            const button = $("#sendButton");

            const result = $("#broadcastResult");

            if (!message) return;

            button.disabled = true;

            button.textContent = "Sending...";

            try {

                const data = await api(
                    "/api/broadcast",
                    {

                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            message
                        })

                    }
                );

                showResult(
                    result,
                    `${data.message} Delivered to ${data.delivered_to} users.`,
                    true
                );

                $("#announcement").value = "";

                await refreshDashboard();

            } catch (error) {

                showResult(
                    result,
                    error.message,
                    false
                );

            } finally {

                button.disabled = false;

                button.textContent = "Send announcement";

            }

        }
    );


    // Refresh
    $("#refreshButton").addEventListener(
        "click",
        refreshDashboard
    );


    // LOGOUT
    $("#logoutButton").addEventListener(
        "click",
        async () => {

            const button = $("#logoutButton");

            const confirmed = confirm(
                "Are you sure you want to sign out?"
            );

            if (!confirmed) return;

            button.disabled = true;

            button.textContent = "Signing out...";

            try {

                await fetch(
                    "/api/logout",
                    {
                        method: "POST",
                        credentials: "same-origin"
                    }
                );

            } catch (error) {

                console.error("Logout error:", error);

            } finally {

                // Arahkan ke halaman login meskipun request gagal
                window.location.replace("/login");

            }

        }
    );


    // Inisialisasi
    showDate();

    refreshDashboard();

    // Update setiap 5 detik
    setInterval(
        refreshDashboard,
        5000
    );

});
