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
        currentView = "group";
        chatTitle.textContent = "Group Chat";
        chatSubtitle.textContent =
            "Percakapan bersama semua pengguna";
        headerAvatar.textContent = "G";

    } else if (recipient === "Pengumuman") {
        currentView = "announcement";
        chatTitle.textContent = "Pengumuman";
        chatSubtitle.textContent =
            "Informasi resmi dari administrator";
        headerAvatar.textContent = "!";

    } else {
        currentView = "private";
        chatTitle.textContent = recipient;
        chatSubtitle.textContent = "Percakapan pribadi";
        headerAvatar.textContent =
            recipient.charAt(0).toUpperCase();
    }

    document
    .getElementById("announcement-button")
    .addEventListener("click", () => {
        updateChatHeader("Pengumuman");
    });

    document.getElementById("group-button")
        .classList.toggle("active", currentView === "group");

    document.querySelectorAll(".user-item").forEach(item => {
        item.classList.toggle(
            "active",
            currentView === "private" &&
            item.dataset.username === recipient
        );
    });

    const announcementButton =
        document.getElementById("announcement-button");

    if (announcementButton) {
        announcementButton.classList.toggle(
            "active",
            currentView === "announcement"
        );
    }

    renderCurrentConversation();
}


function getMessageType(message) {
    // Pengumuman dari admin harus diperiksa terlebih dahulu.
    if (
        message.sender?.toLowerCase() === "admin" &&
        message.recipient === "Semua"
    ) {
        return "announcement";
    }

    // Gunakan tipe pesan yang tersimpan jika tersedia.
    if (message.type) {
        return message.type;
    }

    return message.recipient === "Semua"
        ? "group"
        : "private";
}


function matchesCurrentConversation(message) {
    const type = getMessageType(message);

    if (currentView === "group") {
        return type === "group";
    }

    if (currentView === "announcement") {
        return type === "announcement";
    }

    return (
        type === "private" &&
        (
            (
                message.sender === currentUser &&
                message.recipient === currentRecipient
            ) ||
            (
                message.sender === currentRecipient &&
                message.recipient === currentUser
            )
        )
    );
}

// ==========================================
// USER LIST
// ==========================================


async function loadOnlineUsers() {
    if (userPolling) return;

    userPolling = true;

    try {
        const result = await apiGet("/api/users");

        if (!result.success) {
            throw new Error("Gagal memuat pengguna online.");
        }

        knownUsers = Array.isArray(result.users)
            ? result.users
            : [];

        renderOnlineUsers();
        updateRecipientOptions();

    } catch (error) {
        console.error("Online users:", error);

        userList.replaceChildren();

        const errorMessage = document.createElement("div");
        errorMessage.className = "empty-users";
        errorMessage.textContent = "Gagal memuat pengguna online.";

        userList.appendChild(errorMessage);

        onlineCount.textContent = "0";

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
    if (!matchesCurrentConversation(message)) return;

    const key = String(message.id);

    if (renderedMessageIds.has(key)) return;

    renderedMessageIds.add(key);

    const ownMessage = message.sender === currentUser;
    const type = getMessageType(message);

    const row = document.createElement("div");

    row.className = ownMessage
        ? "message-row own"
        : "message-row";

    if (type === "announcement") {
        row.classList.add("announcement-message");
    }

    const sender = document.createElement("div");
    sender.className = "message-sender";

    sender.textContent = type === "announcement"
        ? `${message.sender}`
        : ownMessage ? "You" : message.sender;

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    bubble.textContent = message.text;

    const time = document.createElement("div");
    time.className = "message-time";
    time.textContent = formatMessageTime(message.timestamp);

    if (!ownMessage || type === "announcement") {
        row.appendChild(sender);
    }

    row.append(bubble, time);
    messageList.appendChild(row);

    messageList.scrollTop = messageList.scrollHeight;
}

function renderCurrentConversation() {
    messageList.replaceChildren();
    renderedMessageIds.clear();

    allMessages
        .filter(matchesCurrentConversation)
        .forEach(renderMessage);

    messageList.scrollTop = messageList.scrollHeight;
}

// ==========================================
// LOAD MESSAGE HISTORY
// ==========================================

async function loadMessageHistory() {
    const result = await apiGet("/api/history");

    allMessages = result.messages || [];

    lastMessageId = allMessages.reduce(
        (highest, message) =>
            Math.max(highest, Number(message.id) || 0),
        0
    );

    renderCurrentConversation();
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

        const newMessages = result.messages || [];

        newMessages.forEach(message => {
            const exists = allMessages.some(
                item => String(item.id) === String(message.id)
            );

            if (!exists) {
                allMessages.push(message);
            }

            lastMessageId = Math.max(
                lastMessageId,
                Number(message.id) || 0
            );
        });

        if (newMessages.length > 0) {
            renderCurrentConversation();
        }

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

        const message = result.message;

        if (
            !allMessages.some(
                item => String(item.id) === String(message.id)
            )
        ) {
            allMessages.push(message);
        }

        lastMessageId = Math.max(
            lastMessageId,
            Number(message.id) || 0
        );

        renderCurrentConversation();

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