
document.addEventListener("DOMContentLoaded", () => {

    const form = document.querySelector("#setupForm");

    const button = document.querySelector("#setupButton");

    const result = document.querySelector("#setupResult");

    form.addEventListener("submit", async (event) => {

        event.preventDefault();

        const username = document
            .querySelector("#username")
            .value.trim();

        const password = document
            .querySelector("#password")
            .value;

        const confirmPassword = document
            .querySelector("#confirmPassword")
            .value;

        if (password !== confirmPassword) {

            result.textContent =
                "Password confirmation does not match.";

            result.className =
                "form-result error-message";

            return;
        }

        button.disabled = true;

        button.textContent = "Creating account...";

        try {

            const response = await fetch(
                "/api/setup-admin",
                {

                    method: "POST",

                    credentials: "same-origin",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        username,
                        password
                    })

                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.error || "Setup gagal."
                );
            }

            result.textContent =
                "Administrator account created successfully.";

            result.className =
                "form-result success-message";

            window.location.replace("/");

        } catch (error) {

            result.textContent = error.message;

            result.className =
                "form-result error-message";

            button.disabled = false;

            button.textContent =
                "Create administrator";
        }

    });

});
