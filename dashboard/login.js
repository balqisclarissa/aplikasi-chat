
document.addEventListener("DOMContentLoaded", () => {

    const form = document.querySelector("#loginForm");

    const button = document.querySelector("#loginButton");

    const result = document.querySelector("#loginResult");

    form.addEventListener("submit", async (event) => {

        event.preventDefault();

        const username = document
            .querySelector("#username")
            .value.trim();

        const password = document
            .querySelector("#password")
            .value;

        button.disabled = true;

        button.textContent = "Signing in...";

        result.textContent = "";

        try {

            const response = await fetch("/api/login", {

                method: "POST",

                credentials: "same-origin",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    username,
                    password
                })

            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || "Login gagal."
                );
            }

            result.textContent = "Login berhasil.";

            result.className = "form-result success-message";

            window.location.replace("/");

        } catch (error) {

            result.textContent = error.message;

            result.className = "form-result error-message";

            button.disabled = false;

            button.textContent = "Sign in to dashboard";

        }

    });

});
