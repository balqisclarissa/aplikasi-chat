const adminForm = document.getElementById("admin-form");

const usernameInput = document.getElementById("username");
const passwordInput = document.getElementById("password");
const confirmInput = document.getElementById("confirm-password");

const confirmGroup = document.getElementById("confirm-group");

const formLabel = document.getElementById("form-label");
const formTitle = document.getElementById("form-title");
const formDescription = document.getElementById("form-description");

const submitButton = document.getElementById("submit-button");
const messageBox = document.getElementById("message-box");

const togglePassword = document.getElementById("toggle-password");

let setupMode = false;

function showMessage(message, type = "error") {
    messageBox.textContent = message;
    messageBox.className = `message-box ${type}`;
}

function clearMessage() {
    messageBox.textContent = "";
    messageBox.className = "message-box hidden";
}

function updateForm() {
    clearMessage();

    if (setupMode) {
        formLabel.textContent = "FIRST TIME SETUP";
        formTitle.textContent = "Create Administrator";

        formDescription.textContent =
            "Belum ada akun admin. Buat akun administrator pertama untuk mengaktifkan dashboard.";

        confirmGroup.classList.remove("hidden");
        confirmInput.required = true;

        passwordInput.autocomplete = "new-password";

        submitButton.innerHTML =
            'Create Administrator <span>→</span>';

    } else {
        formLabel.textContent = "ADMIN PORTAL";
        formTitle.textContent = "Administrator Login";

        formDescription.textContent =
            "Masuk menggunakan akun administrator NetTalk.";

        confirmGroup.classList.add("hidden");
        confirmInput.required = false;

        passwordInput.autocomplete = "current-password";

        submitButton.innerHTML =
            'Login to Dashboard <span>→</span>';
    }
}

async function checkAdminSetup() {
    try {
        const response = await fetch("/api/setup-status", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error("Gagal memeriksa status admin.");
        }

        const result = await response.json();

        setupMode = !result.admin_exists;
        updateForm();

    } catch (error) {
        showMessage(error.message);
    }
}

async function checkAdminSession() {
    try {
        const response = await fetch("/api/me", {
            credentials: "same-origin"
        });

        if (!response.ok) return;

        const result = await response.json();

        if (result.account.role === "admin") {
            window.location.href = "/admin/dashboard";
        }

    } catch (error) {
        console.error("Session check:", error);
    }
}

togglePassword.addEventListener("click", () => {
    const isHidden = passwordInput.type === "password";

    passwordInput.type = isHidden ? "text" : "password";

    togglePassword.textContent = isHidden
        ? "Hide"
        : "Show";

    togglePassword.setAttribute(
        "aria-label",
        isHidden ? "Sembunyikan password" : "Tampilkan password"
    );
});

adminForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearMessage();

    const username = usernameInput.value.trim();
    const password = passwordInput.value;

    if (setupMode && password !== confirmInput.value) {
        showMessage("Konfirmasi password tidak cocok.");
        return;
    }

    const endpoint = setupMode
        ? "/api/admin/setup"
        : "/api/admin/login";

    submitButton.disabled = true;
    submitButton.textContent = "Memproses...";

    try {
        const response = await fetch(endpoint, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            credentials: "same-origin",
            body: JSON.stringify({
                username,
                password
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.message || "Autentikasi gagal."
            );
        }

        showMessage(result.message, "success");

        window.location.href = "/admin/dashboard";

    } catch (error) {
        showMessage(error.message);

    } finally {
        submitButton.disabled = false;

        submitButton.innerHTML = setupMode
            ? 'Create Administrator <span>→</span>'
            : 'Login to Dashboard <span>→</span>';
    }
});

async function initializeAdminLogin() {
    await checkAdminSession();
    await checkAdminSetup();
}

initializeAdminLogin();