const navItems = document.querySelectorAll(".nav-item");
const sections = document.querySelectorAll(".dashboard-section");

const pageTitle = document.getElementById("page-title");

const adminName = document.getElementById("admin-name");
const welcomeName = document.getElementById("welcome-name");

const adminAvatar = document.getElementById("admin-avatar");
const topbarAvatar = document.getElementById("topbar-avatar");

const accountsTable = document.getElementById("accounts-table");
const messagesTable = document.getElementById("messages-table");

const recentMessages = document.getElementById("recent-messages");

const userSearch = document.getElementById("user-search");
const messageFilter = document.getElementById("message-filter");

const userModal = document.getElementById("user-modal");
const createUserForm = document.getElementById("create-user-form");

const broadcastForm = document.getElementById("broadcast-form");
const broadcastInput = document.getElementById("broadcast-message");

let accounts = [];
let messages = [];

let currentAdmin = null;

const sectionTitles = {
    overview: "Dashboard Overview",
    users: "User Management",
    messages: "Message Monitoring",
    broadcast: "Announcements"
};

// ==========================================
// API HELPERS
// ==========================================

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        cache: "no-store",
        ...options
    });

    let result;

    try {
        result = await response.json();
    } catch {
        throw new Error("Respons server tidak valid.");
    }

    if (!response.ok) {
        if (response.status === 401) {
            window.location.href = "/admin/login";
        }

        throw new Error(
            result.message || "Permintaan gagal."
        );
    }

    return result;
}

async function apiGet(url) {
    return apiRequest(url);
}

async function apiPost(url, data) {
    return apiRequest(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });
}

async function apiDelete(url) {
    return apiRequest(url, {
        method: "DELETE"
    });
}

// ==========================================
// HELPERS
// ==========================================

function formatDate(timestamp) {
    if (!timestamp) return "-";

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return "-";
    }

    return date.toLocaleString("id-ID", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
    });
}

function showFeedback(element, message, type = "error") {
    element.textContent = message;
    element.className = `feedback ${type}`;
}

function clearFeedback(element) {
    element.textContent = "";
    element.className = "feedback hidden";
}

function createCell(text, className = "") {
    const cell = document.createElement("td");

    cell.textContent = String(text ?? "");

    if (className) {
        cell.className = className;
    }

    return cell;
}

function createEmptyRow(colspan, message) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = colspan;
    cell.className = "empty-state";
    cell.textContent = message;

    row.appendChild(cell);

    return row;
}

// ==========================================
// NAVIGATION
// ==========================================

function switchSection(sectionName) {
    sections.forEach(section => {
        section.classList.toggle(
            "hidden",
            section.id !== `section-${sectionName}`
        );
    });

    navItems.forEach(item => {
        item.classList.toggle(
            "active",
            item.dataset.section === sectionName
        );
    });

    pageTitle.textContent =
        sectionTitles[sectionName] || "Dashboard";

    if (sectionName === "overview") {
        loadOverview();
    }

    if (sectionName === "users") {
        loadAccounts();
    }

    if (sectionName === "messages") {
        loadMessages();
    }
}

navItems.forEach(item => {
    item.addEventListener("click", () => {
        switchSection(item.dataset.section);
    });
});

// ==========================================
// ADMIN PROFILE
// ==========================================

async function loadAdminProfile() {
    const result = await apiGet("/api/me");

    if (result.account.role !== "admin") {
        window.location.href = "/";
        return false;
    }

    currentAdmin = result.account.username;

    adminName.textContent = currentAdmin;
    welcomeName.textContent = currentAdmin;

    const initial = currentAdmin.charAt(0).toUpperCase();

    adminAvatar.textContent = initial;
    topbarAvatar.textContent = initial;

    return true;
}

// ==========================================
// OVERVIEW
// ==========================================

async function loadOverview() {
    try {
        const [statusResult, accountsResult, messagesResult] =
            await Promise.all([
                apiGet("/api/admin/status"),
                apiGet("/api/admin/accounts"),
                apiGet("/api/admin/messages")
            ]);

        accounts = accountsResult.accounts || [];
        messages = messagesResult.messages || [];

        const stats = statusResult.stats || {};

        document.getElementById("stat-accounts").textContent =
            accounts.length;

        document.getElementById("stat-online").textContent =
            stats.online_users ?? 0;

        document.getElementById("stat-messages").textContent =
            stats.total_messages ?? 0;

        document.getElementById("stat-groups").textContent =
            stats.group_messages ?? 0;

        renderRecentMessages();

    } catch (error) {
        console.error("Overview:", error);
    }
}

function renderRecentMessages() {
    recentMessages.replaceChildren();

    const latest = messages.slice(-5).reverse();

    if (latest.length === 0) {
        const empty = document.createElement("div");

        empty.className = "empty-state";
        empty.textContent = "Belum ada aktivitas pesan.";

        recentMessages.appendChild(empty);
        return;
    }

    latest.forEach(message => {
        const item = document.createElement("div");
        item.className = "recent-message";

        const avatar = document.createElement("div");
        avatar.className = "recent-avatar";
        avatar.textContent = String(
            message.sender || "?"
        ).charAt(0).toUpperCase();

        const info = document.createElement("div");
        info.className = "recent-info";

        const name = document.createElement("strong");

        name.textContent =
            `${message.sender} → ${message.recipient}`;

        const text = document.createElement("p");
        text.textContent = message.text;

        info.append(name, text);

        const time = document.createElement("span");
        time.className = "recent-time";
        time.textContent = formatDate(message.timestamp);

        item.append(avatar, info, time);

        recentMessages.appendChild(item);
    });
}

// ==========================================
// USER MANAGEMENT
// ==========================================

async function loadAccounts() {
    try {
        const result = await apiGet("/api/admin/accounts");

        accounts = result.accounts || [];

        renderAccounts();

    } catch (error) {
        console.error("Accounts:", error);
    }
}

function renderAccounts() {
    accountsTable.replaceChildren();

    const keyword = userSearch.value.trim().toLowerCase();

    const filtered = accounts.filter(account => {
        return account.username.toLowerCase().includes(keyword);
    });

    if (filtered.length === 0) {
        accountsTable.appendChild(
            createEmptyRow(4, "Tidak ada akun ditemukan.")
        );
        return;
    }

    filtered.forEach(account => {
        const row = document.createElement("tr");

        const usernameCell = createCell(account.username);

        const roleCell = document.createElement("td");

        const badge = document.createElement("span");

        badge.className =
            `role-badge ${account.role === "admin" ? "admin" : "user"}`;

        badge.textContent = account.role.toUpperCase();

        roleCell.appendChild(badge);

        const dateCell = createCell(
            formatDate(account.created_at)
        );

        const actionCell = document.createElement("td");

        if (account.role === "user") {
            const deleteButton = document.createElement("button");

            deleteButton.type = "button";
            deleteButton.className = "delete-button";
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", () => {
                deleteAccount(account.username);
            });

            actionCell.appendChild(deleteButton);

        } else {
            actionCell.textContent = "Protected";
        }

        row.append(
            usernameCell,
            roleCell,
            dateCell,
            actionCell
        );

        accountsTable.appendChild(row);
    });
}

userSearch.addEventListener("input", renderAccounts);

async function deleteAccount(username) {
    const confirmed = window.confirm(
        `Hapus akun "${username}"? Tindakan ini tidak dapat dibatalkan.`
    );

    if (!confirmed) return;

    try {
        await apiDelete(
            `/api/admin/accounts/${encodeURIComponent(username)}`
        );

        await loadAccounts();

    } catch (error) {
        alert(error.message);
    }
}

// ==========================================
// CREATE USER MODAL
// ==========================================

const openCreateUser = document.getElementById("open-create-user");
const closeUserModal = document.getElementById("close-user-modal");
const cancelUserModal = document.getElementById("cancel-user-modal");

const userFormFeedback = document.getElementById(
    "user-form-feedback"
);

function openModal() {
    userModal.classList.remove("hidden");

    clearFeedback(userFormFeedback);

    document.getElementById("new-username").focus();
}

function closeModal() {
    userModal.classList.add("hidden");

    createUserForm.reset();
    clearFeedback(userFormFeedback);
}

openCreateUser.addEventListener("click", openModal);
closeUserModal.addEventListener("click", closeModal);
cancelUserModal.addEventListener("click", closeModal);

userModal.addEventListener("click", event => {
    if (event.target === userModal) {
        closeModal();
    }
});

document.addEventListener("keydown", event => {
    if (
        event.key === "Escape" &&
        !userModal.classList.contains("hidden")
    ) {
        closeModal();
    }
});

createUserForm.addEventListener("submit", async event => {
    event.preventDefault();

    const username = document
        .getElementById("new-username")
        .value.trim();

    const password = document
        .getElementById("new-password")
        .value;

    const button = document.getElementById(
        "create-user-button"
    );

    button.disabled = true;
    button.textContent = "Creating...";

    clearFeedback(userFormFeedback);

    try {
        await apiPost("/api/admin/accounts", {
            username,
            password
        });

        closeModal();

        await loadAccounts();

    } catch (error) {
        showFeedback(
            userFormFeedback,
            error.message
        );

    } finally {
        button.disabled = false;
        button.textContent = "Create Account";
    }
});

// ==========================================
// MESSAGE MONITORING
// ==========================================

async function loadMessages() {
    try {
        const result = await apiGet("/api/admin/messages");

        messages = result.messages || [];

        renderMessages();

    } catch (error) {
        console.error("Messages:", error);
    }
}

function renderMessages() {
    messagesTable.replaceChildren();

    const filter = messageFilter.value;

    const filtered = messages.filter(message => {
        if (filter === "private") {
            return message.recipient !== "Semua";
        }

        if (filter === "group") {
            return message.recipient === "Semua";
        }

        return true;
    });

    if (filtered.length === 0) {
        messagesTable.appendChild(
            createEmptyRow(4, "Belum ada pesan.")
        );
        return;
    }

    filtered.slice().reverse().forEach(message => {
        const row = document.createElement("tr");

        row.append(
            createCell(formatDate(message.timestamp)),
            createCell(message.sender),
            createCell(
                message.recipient === "Semua"
                    ? "Group Chat"
                    : message.recipient
            ),
            createCell(message.text, "message-cell")
        );

        messagesTable.appendChild(row);
    });
}

messageFilter.addEventListener("change", renderMessages);

document
    .getElementById("refresh-messages")
    .addEventListener("click", loadMessages);

// ==========================================
// BROADCAST ANNOUNCEMENT
// ==========================================

const broadcastFeedback = document.getElementById(
    "broadcast-feedback"
);

const broadcastButton = document.getElementById(
    "broadcast-button"
);

const characterCount = document.getElementById(
    "character-count"
);

broadcastInput.addEventListener("input", () => {
    characterCount.textContent =
        `${broadcastInput.value.length} / 5000 characters`;
});

broadcastForm.addEventListener("submit", async event => {
    event.preventDefault();

    const text = broadcastInput.value.trim();

    if (!text) {
        showFeedback(
            broadcastFeedback,
            "Pengumuman tidak boleh kosong."
        );
        return;
    }

    const confirmed = window.confirm(
        "Kirim pengumuman ini ke seluruh pengguna?"
    );

    if (!confirmed) return;

    broadcastButton.disabled = true;
    broadcastButton.textContent = "Sending...";

    clearFeedback(broadcastFeedback);

    try {
        const result = await apiPost(
            "/api/admin/broadcast",
            { text }
        );

        showFeedback(
            broadcastFeedback,
            result.message,
            "success"
        );

        broadcastForm.reset();

        characterCount.textContent = "0 / 5000 characters";

    } catch (error) {
        showFeedback(
            broadcastFeedback,
            error.message
        );

    } finally {
        broadcastButton.disabled = false;
        broadcastButton.textContent = "Send Announcement";
    }
});

// ==========================================
// LOGOUT
// ==========================================

document
    .getElementById("logout-button")
    .addEventListener("click", async () => {

        const confirmed = window.confirm(
            "Apakah kamu yakin ingin keluar dari dashboard?"
        );

        if (!confirmed) return;

        try {
            await apiPost("/api/logout", {});

        } catch (error) {
            console.error("Logout:", error);

        } finally {
            window.location.href = "/admin/login";
        }
    });

// ==========================================
// INITIALIZATION
// ==========================================

async function initializeDashboard() {
    try {
        const authorized = await loadAdminProfile();

        if (!authorized) return;

        await loadOverview();

        setInterval(() => {
            const activeSection = document.querySelector(
                ".nav-item.active"
            );

            if (!activeSection) return;

            const section = activeSection.dataset.section;

            if (section === "overview") {
                loadOverview();
            }

            if (section === "messages") {
                loadMessages();
            }

        }, 10000);

    } catch (error) {
        console.error("Dashboard initialization:", error);
    }
}

initializeDashboard();