const messageList = document.getElementById("message-list");
const userList = document.getElementById("user-list");

const messageForm = document.getElementById("message-form");
const messageInput = document.getElementById("message-input");

const recipientSelect = document.getElementById("recipient-select");

const logoutButton = document.getElementById("logout-button");

const profileName = document.getElementById("profile-name");
const profileAvatar = document.getElementById("profile-avatar");

const onlineCount = document.getElementById("online-count");

const chatTitle = document.getElementById("chat-title");
const chatSubtitle = document.getElementById("chat-subtitle");
const headerAvatar = document.getElementById("header-avatar");

let currentUser = null;
let lastMessageId = 0;

let currentRecipient = "Semua";

let knownUsers = [];
let renderedMessageIds = new Set();

let messagePolling = false;
let userPolling = false;
let sendingMessage = false;

// ==========================================
// API HELPERS
// ==========================================

async function apiGet(url) {
    const response = await fetch(url, {
        credentials: "same-origin",
        cache: "no-store"
    });

    const result = await response.json();

    if (!response.ok) {
        if (response.status === 401) {
            window.location.href = "/";
        }

        throw new Error(
            result.message || "Gagal mengambil data."
        );
    }

    return result;
}

async function apiPost(url, data = {}) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        credentials: "same-origin",
        body: JSON.stringify(data)
    });

    const result = await response.json();

    if (!response.ok) {
        if (response.status === 401) {
            window.location.href = "/";
        }

        throw new Error(
            result.message || "Permintaan gagal."
        );
    }

    return result;
}

// ==========================================
// CURRENT USER
// ==========================================

async function loadCurrentUser() {
    const result = await apiGet("/api/me");

    if (result.account.role !== "user") {
        window.location.href = "/admin/dashboard";
        return;
    }

    currentUser = result.account.username;

    profileName.textContent = currentUser;
    profileAvatar.textContent = currentUser
        .charAt(0)
        .toUpperCase();
}

// ==========================================
// CHAT HEADER
// ==========================================

function updateChatHeader(recipient) {
    currentRecipient = recipient;

    if (recipient === "Semua") {
        chatTitle.textContent = "Group Chat";

        chatSubtitle.textContent =
            "Percakapan bersama semua pengguna";

        headerAvatar.textContent = "G";

    } else {
        chatTitle.textContent = recipient;

        chatSubtitle.textContent =
            "Percakapan pribadi";

        headerAvatar.textContent =
            recipient.charAt(0).toUpperCase();
    }

    document
        .getElementById("group-button")
        .classList.toggle(
            "active",
            recipient === "Semua"
        );

    document.querySelectorAll(".user-item").forEach(item => {
        item.classList.toggle(
            "active",
            item.dataset.username === recipient
        );
    });
}

// ==========================================
// USER LIST
// ==========================================

async function loadOnlineUsers() {
    if (userPolling) return;

    userPolling = true;

    try {
        const result = await apiGet("/api/users");

        knownUsers = result.users || [];

        renderOnlineUsers();
        updateRecipientOptions();

    } catch (error) {
        console.error("Online users:", error);

    } finally {
        userPolling = false;
    }
}

function renderOnlineUsers() {
    userList.replaceChildren();

    onlineCount.textContent = knownUsers.length;

    if (knownUsers.length === 0) {
        const empty = document.createElement("div");

        empty.className = "empty-users";
        empty.textContent = "Belum ada pengguna online.";

        userList.appendChild(empty);
        return;
    }

    knownUsers.forEach(username => {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "user-item";
        button.dataset.username = username;

        const avatar = document.createElement("div");
        avatar.className = "user-avatar";
        avatar.textContent = username.charAt(0).toUpperCase();

        const name = document.createElement("span");
        name.className = "user-name";
        name.textContent = username;

        const status = document.createElement("span");
        status.className = "user-status";

        button.append(avatar, name, status);

        button.addEventListener("click", () => {
            recipientSelect.value = username;
            updateChatHeader(username);
        });

        userList.appendChild(button);
    });

    updateChatHeader(currentRecipient);
}

function updateRecipientOptions() {
    const previousValue = currentRecipient;

    recipientSelect.replaceChildren();

    const groupOption = document.createElement("option");

    groupOption.value = "Semua";
    groupOption.textContent = "Group Chat";

    recipientSelect.appendChild(groupOption);

    knownUsers.forEach(username => {
        const option = document.createElement("option");

        option.value = username;
        option.textContent = username;

        recipientSelect.appendChild(option);
    });

    const previousUserExists =
        knownUsers.includes(previousValue);

    if (previousValue !== "Semua" && !previousUserExists) {
        currentRecipient = "Semua";
    }

    recipientSelect.value = currentRecipient;

    updateChatHeader(currentRecipient);
}

// ==========================================
// MESSAGE TIME
// ==========================================

function formatMessageTime(timestamp) {
    if (!timestamp) return "";

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    return date.toLocaleTimeString("id-ID", {
        hour: "2-digit",
        minute: "2-digit"
    });
}

function formatMessageDate(timestamp) {
    if (!timestamp) return "";

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    return date.toLocaleDateString("id-ID", {
        day: "numeric",
        month: "long",
        year: "numeric"
    });
}

// ==========================================
// RENDER MESSAGE
// ==========================================

function renderMessage(message) {
    if (renderedMessageIds.has(message.id)) {
        return;
    }

    renderedMessageIds.add(message.id);

    const ownMessage = message.sender === currentUser;

    const row = document.createElement("div");

    row.className = ownMessage
        ? "message-row own"
        : "message-row";

    const sender = document.createElement("div");

    sender.className = "message-sender";

    sender.textContent = ownMessage
        ? "You"
        : message.sender;

    const bubble = document.createElement("div");

    bubble.className = "message-bubble";

    bubble.textContent = message.text;

    const time = document.createElement("div");

    time.className = "message-time";

    time.textContent = formatMessageTime(
        message.timestamp
    );

    if (!ownMessage) {
        row.appendChild(sender);
    }

    row.append(bubble, time);

    messageList.appendChild(row);

    messageList.scrollTop = messageList.scrollHeight;

    const id = Number(message.id);

    if (Number.isFinite(id)) {
        lastMessageId = Math.max(
            lastMessageId,
            id
        );
    }
}

// ==========================================
// LOAD MESSAGE HISTORY
// ==========================================

async function loadMessageHistory() {
    const result = await apiGet("/api/history");

    messageList.replaceChildren();

    renderedMessageIds.clear();
    lastMessageId = 0;

    result.messages.forEach(message => {
        renderMessage(message);
    });

    messageList.scrollTop = messageList.scrollHeight;
}

// ==========================================
// POLLING NEW MESSAGES
// ==========================================

async function pollMessages() {
    if (messagePolling) return;

    messagePolling = true;

    try {
        const result = await apiGet(
            `/api/messages/new?after=${lastMessageId}`
        );

        result.messages.forEach(message => {
            renderMessage(message);
        });

    } catch (error) {
        console.error("Message polling:", error);

    } finally {
        messagePolling = false;
    }
}

// ==========================================
// SEND MESSAGE
// ==========================================

messageForm.addEventListener("submit", async event => {
    event.preventDefault();

    if (sendingMessage) return;

    const text = messageInput.value.trim();

    if (!text) return;

    const recipient = recipientSelect.value;

    sendingMessage = true;

    const sendButton = document.getElementById(
        "send-button"
    );

    sendButton.disabled = true;

    try {
        const result = await apiPost(
            "/api/messages",
            {
                recipient,
                text
            }
        );

        renderMessage(result.message);

        messageInput.value = "";
        messageInput.focus();

    } catch (error) {
        alert(error.message);

    } finally {
        sendingMessage = false;
        sendButton.disabled = false;
    }
});

// ==========================================
// CHANGE RECIPIENT
// ==========================================

recipientSelect.addEventListener("change", () => {
    updateChatHeader(recipientSelect.value);
});

document
    .getElementById("group-button")
    .addEventListener("click", () => {
        recipientSelect.value = "Semua";
        updateChatHeader("Semua");
    });

// ==========================================
// LOGOUT
// ==========================================

logoutButton.addEventListener("click", async () => {
    const confirmed = window.confirm(
        "Apakah kamu yakin ingin logout?"
    );

    if (!confirmed) return;

    try {
        await apiPost("/api/logout");

    } catch (error) {
        console.error("Logout:", error);

    } finally {
        window.location.href = "/";
    }
});

// ==========================================
// INITIALIZATION
// ==========================================

async function initializeChat() {
    try {
        await loadCurrentUser();

        await loadOnlineUsers();

        await loadMessageHistory();

        updateChatHeader("Semua");

        // Memperbarui daftar online setiap 5 detik.
        setInterval(() => {
            loadOnlineUsers();
        }, 5000);

        // Memeriksa pesan baru setiap 2 detik.
        setInterval(() => {
            pollMessages();
        }, 2000);

    } catch (error) {
        console.error("Initialization:", error);

        window.location.href = "/";
    }
}

initializeChat();