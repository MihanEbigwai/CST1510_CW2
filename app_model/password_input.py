"""
Interactive registration component for QuakeMaster.
"""

import streamlit as st


registration_component = st.components.v2.component(
    "quakemaster_registration",

    html=r"""
    <form id="registration-form">

        <label for="username">Username</label>

        <input
            id="username"
            type="text"
            placeholder="Choose a username"
            autocomplete="username"
            required
        >

        <label for="password">Password</label>

        <div class="password-field">

            <input
                id="password"
                type="password"
                placeholder="Create a password"
                autocomplete="new-password"
                required
            >

            <button
                type="button"
                id="toggle-password"
                class="visibility-button"
            >
                Show
            </button>

        </div>

        <div class="strength-header">
            <span>Password strength</span>
            <span id="strength-text">Not entered</span>
        </div>

        <div class="strength-bar">
            <div id="strength-fill"></div>
        </div>

        <div class="requirements">

            <div id="length-rule" class="rule">
                <span class="indicator">○</span>
                At least 8 characters
            </div>

            <div id="uppercase-rule" class="rule">
                <span class="indicator">○</span>
                An uppercase letter
            </div>

            <div id="lowercase-rule" class="rule">
                <span class="indicator">○</span>
                A lowercase letter
            </div>

            <div id="number-rule" class="rule">
                <span class="indicator">○</span>
                A number
            </div>

            <div id="special-rule" class="rule">
                <span class="indicator">○</span>
                A special character
            </div>

        </div>

        <label for="confirm">Confirm password</label>

        <div class="password-field">

            <input
                id="confirm"
                type="password"
                placeholder="Repeat your password"
                autocomplete="new-password"
                required
            >

            <button
                type="button"
                id="toggle-confirm"
                class="visibility-button"
            >
                Show
            </button>

        </div>

        <div id="match-message"></div>

        <div id="error-message" role="alert"></div>

        <button
            type="submit"
            id="register-button"
            disabled
        >
            Create account
        </button>

    </form>
    """,

    css="""
    * {
        box-sizing: border-box;
    }

    #registration-form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        font-family: inherit;
        color: var(--st-text-color, inherit);
    }

    label {
        font-size: 14px;
        font-weight: 500;
    }

    input {
        width: 100%;
        min-width: 0;
        padding: 12px 14px;
        border: 1px solid rgba(128, 128, 128, 0.3);
        border-radius: 8px;
        background: var(--st-secondary-background-color, transparent);
        color: inherit;
        font: inherit;
    }

    input:focus {
        outline: 2px solid var(--st-primary-color, #2563eb);
        outline-offset: 1px;
    }

    .password-field {
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .visibility-button {
        padding: 10px 14px;
        border: 1px solid rgba(128, 128, 128, 0.3);
        border-radius: 8px;
        background: transparent;
        color: inherit;
        cursor: pointer;
    }

    .strength-header {
        display: flex;
        justify-content: space-between;
        font-size: 13px;
        font-weight: 500;
    }

    .strength-bar {
        height: 7px;
        width: 100%;
        border-radius: 10px;
        background: rgba(128, 128, 128, 0.2);
        overflow: hidden;
    }

    #strength-fill {
        height: 100%;
        width: 0%;
        border-radius: 10px;
        transition: width 0.2s, background-color 0.2s;
    }

    .requirements {
        display: flex;
        flex-direction: column;
        gap: 7px;
        padding: 8px 0 14px;
    }

    .rule {
        font-size: 13px;
        color: #858585;
        transition: color 0.2s;
    }

    .rule.valid {
        color: #16a34a;
    }

    .indicator {
        display: inline-block;
        width: 20px;
    }

    #match-message,
    #error-message {
        font-size: 13px;
    }

    #error-message {
        color: #ef4444;
    }

    #register-button {
        padding: 13px;
        border: none;
        border-radius: 8px;
        background: var(--st-primary-color, #2563eb);
        color: white;
        font-size: 14px;
        font-weight: 600;
        cursor: pointer;
    }

    #register-button:disabled {
        opacity: 0.4;
        cursor: not-allowed;
    }
    """,

    js=r"""
    export default function(component) {

        const {
            parentElement,
            setTriggerValue
        } = component;

        const form = parentElement.querySelector(
            "#registration-form"
        );

        const username = parentElement.querySelector("#username");
        const password = parentElement.querySelector("#password");
        const confirm = parentElement.querySelector("#confirm");

        const strengthFill = parentElement.querySelector(
            "#strength-fill"
        );

        const strengthText = parentElement.querySelector(
            "#strength-text"
        );

        const matchMessage = parentElement.querySelector(
            "#match-message"
        );

        const errorMessage = parentElement.querySelector(
            "#error-message"
        );

        const registerButton = parentElement.querySelector(
            "#register-button"
        );

        const togglePassword = parentElement.querySelector(
            "#toggle-password"
        );

        const toggleConfirm = parentElement.querySelector(
            "#toggle-confirm"
        );

        const specialCharacters =
            "!@#$%^&*()-_=+[]{};:'\",.<>/?\\|`~";

        function toggleVisibility(input, button) {

            const isHidden = input.type === "password";

            input.type = isHidden ? "text" : "password";

            button.textContent = isHidden ? "Hide" : "Show";

            button.setAttribute(
                "aria-pressed",
                String(isHidden)
            );
        }

        function updateRule(id, valid) {

            const rule = parentElement.querySelector(id);

            rule.classList.toggle("valid", valid);

            rule.querySelector(".indicator").textContent =
                valid ? "✓" : "○";
        }

        function validate() {

            const value = password.value;

            const rules = [
                Array.from(value).length >= 8,
                /[A-Z]/.test(value),
                /[a-z]/.test(value),
                /[0-9]/.test(value),
                Array.from(value).some(
                    char => specialCharacters.includes(char)
                )
            ];

            const ruleIds = [
                "#length-rule",
                "#uppercase-rule",
                "#lowercase-rule",
                "#number-rule",
                "#special-rule"
            ];

            rules.forEach((valid, index) => {
                updateRule(ruleIds[index], valid);
            });

            const score = rules.filter(Boolean).length;

            const labels = [
                "Very weak",
                "Very weak",
                "Weak",
                "Moderate",
                "Good",
                "Strong"
            ];

            const colors = [
                "#ef4444",
                "#ef4444",
                "#f97316",
                "#eab308",
                "#84cc16",
                "#16a34a"
            ];

            strengthFill.style.width = `${score * 20}%`;
            strengthFill.style.backgroundColor = colors[score];

            strengthText.textContent =
                value.length === 0
                ? "Not entered"
                : labels[score];

            strengthText.style.color =
                value.length === 0
                ? "inherit"
                : colors[score];

            const passwordsMatch =
                confirm.value !== "" &&
                confirm.value === value;

            if (confirm.value === "") {

                matchMessage.textContent = "";

            } else if (passwordsMatch) {

                matchMessage.textContent = "✓ Passwords match";
                matchMessage.style.color = "#16a34a";

            } else {

                matchMessage.textContent = "Passwords do not match";
                matchMessage.style.color = "#ef4444";
            }

            const byteLength =
                new TextEncoder().encode(value).length;

            const validLength = byteLength <= 72;

            errorMessage.textContent = validLength
                ? ""
                : "Password exceeds the maximum length.";

            registerButton.disabled = !(
                username.value.trim() !== "" &&
                score === 5 &&
                passwordsMatch &&
                validLength
            );

            return !registerButton.disabled;
        }

        function submitRegistration(event) {

            event.preventDefault();

            if (!validate()) {
                return;
            }

            const registration = {
                username: username.value.trim(),
                password: password.value,
                confirm: confirm.value
            };

            password.value = "";
            confirm.value = "";

            password.type = "password";
            confirm.type = "password";

            togglePassword.textContent = "Show";
            toggleConfirm.textContent = "Show";

            validate();

            setTriggerValue("registration", registration);
        }

        const showPassword = () => {
            toggleVisibility(password, togglePassword);
        };

        const showConfirm = () => {
            toggleVisibility(confirm, toggleConfirm);
        };

        username.addEventListener("input", validate);
        password.addEventListener("input", validate);
        confirm.addEventListener("input", validate);

        togglePassword.addEventListener(
            "click", showPassword
        );

        toggleConfirm.addEventListener(
            "click", showConfirm
        );

        form.addEventListener(
            "submit", submitRegistration
        );

        validate();

        return () => {

            username.removeEventListener("input", validate);
            password.removeEventListener("input", validate);
            confirm.removeEventListener("input", validate);

            togglePassword.removeEventListener(
                "click", showPassword
            );

            toggleConfirm.removeEventListener(
                "click", showConfirm
            );

            form.removeEventListener(
                "submit", submitRegistration
            );
        };
    }
    """
)


def registration_form():
    """Display the registration component and return submitted data."""

    result = registration_component(
        key="quakemaster_registration",
        on_registration_change=lambda: None
    )

    return result.registration