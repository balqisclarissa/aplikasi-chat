const loginTab = document.getElementById("login-tab");
const registerTab = document.getElementById("register-tab");

const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");

const formTitle = document.getElementById("form-title");
const formDescription = document.getElementById("form-description");

const messageBox = document.getElementById("message-box");

function showMessage(message, type = "error") {
    messageBox.textContent = message;
    messageBox.className = `message-box ${type}`;
}

function clearMessage() {
    messageBox.textContent = "";
    messageBox.className = "message-box hidden";
}

function switchForm(mode) {
    clearMessage();

    if (mode === "login") {
        loginTab.classList.add("active");
        registerTab.classList.remove("active");

        loginForm.classList.remove("hidden");
        registerForm.classList.add("hidden");

        formTitle.textContent = "Welcome back!";
        formDescription.textContent =
            "Login untuk melanjutkan percakapan.";
    } else {
        registerTab.classList.add("active");
        loginTab.classList.remove("active");

        registerForm.classList.remove("hidden");
        loginForm.classList.add("hidden");

        formTitle.textContent = "Create an account";
        formDescription.textContent =
            "Daftar untuk mulai menggunakan Chatting Website.";
    }
}

loginTab.addEventListener("click", () => {
    switchForm("login");
});

registerTab.addEventListener("click", () => {
    switchForm("register");
});

async function apiRequest(url, data) {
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
        throw new Error(
            result.message || "Terjadi kesalahan."
        );
    }

    return result;
}

// ==========================================
// LOGIN
// ==========================================

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearMessage();

    const button = loginForm.querySelector("button");

    const username = document
        .getElementById("login-username")
        .value.trim();

    const password = document
        .getElementById("login-password")
        .value;

    button.disabled = true;
    button.textContent = "Memproses...";

    try {
        const result = await apiRequest(
            "/api/login",
            {
                username,
                password
            }
        );

        showMessage(
            result.message,
            "success"
        );

        window.location.href = "/chat";

    } catch (error) {
        showMessage(error.message);

    } finally {
        button.disabled = false;
        button.innerHTML = 'Login to Chatting Website <span>→</span>';
    }
});

// ==========================================
// REGISTRATION
// ==========================================

registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearMessage();

    const button = registerForm.querySelector("button");

    const username = document
        .getElementById("register-username")
        .value.trim();

    const password = document
        .getElementById("register-password")
        .value;

    const confirmation = document
        .getElementById("confirm-password")
        .value;

    if (password !== confirmation) {
        showMessage("Konfirmasi password tidak cocok.");
        return;
    }

    button.disabled = true;
    button.textContent = "Membuat akun...";

    try {
        const result = await apiRequest(
            "/api/register",
            {
                username,
                password
            }
        );

        showMessage(
            result.message + " Silakan login.",
            "success"
        );

        registerForm.reset();

        setTimeout(() => {
            switchForm("login");

            document.getElementById(
                "login-username"
            ).value = username;

        }, 1000);

    } catch (error) {
        showMessage(error.message);

    } finally {
        button.disabled = false;
        button.innerHTML = 'Create Account <span>→</span>';
    }
});

// ==========================================
// INITIAL SESSION CHECK
// ==========================================

async function checkExistingSession() {
    try {
        const response = await fetch("/api/me", {
            credentials: "same-origin"
        });

        if (!response.ok) return;

        const result = await response.json();

        if (result.account.role === "user") {
            window.location.href = "/chat";
        } else if (result.account.role === "admin") {
            window.location.href = "/admin/dashboard";
        }

    } catch (error) {
        console.error("Session check:", error);
    }
}

checkExistingSession();