"use strict";

const layout = document.querySelector(".auth-layout");
const notice = document.getElementById("client-notice");
const socialTemplate = document.getElementById("social-template");
const mobile = window.matchMedia("(max-width: 767px)");
const screens = ["welcome", "login", "register", "reset"];

// Reuse the provider controls on both account forms.
document.querySelectorAll("[data-social]").forEach(container => {
    container.append(socialTemplate.content.cloneNode(true));
});

function showNotice(message) {
    notice.textContent = message;
    notice.hidden = false;
}

function syncPanels() {
    const current = layout.dataset.screen;
    const active = current === "welcome" ? "login" : current;
    document.querySelectorAll("[data-panel]").forEach(panel => {
        panel.inert = panel.dataset.panel !== active || (current === "welcome" && mobile.matches);
    });
}

function navigate(screen, push = true) {
    if (!screens.includes(screen)) return;
    layout.dataset.screen = screen;
    notice.hidden = true;
    document.querySelectorAll('input[type="password"], .password-field input').forEach(input => {
        input.value = "";
        input.type = "password";
    });
    document.querySelectorAll(".visibility").forEach(button => {
        button.setAttribute("aria-pressed", "false");
        button.setAttribute("aria-label", "Show password");
    });
    if (push) history.pushState({ screen }, "", layout.dataset[`${screen}Url`]);
    syncPanels();
    window.scrollTo(0, 0);
    if (screen !== "welcome") document.getElementById(`${screen}-heading`)?.focus({ preventScroll: true });
}

history.replaceState({ screen: layout.dataset.screen }, "", location.href);
syncPanels();
mobile.addEventListener("change", syncPanels);
window.addEventListener("popstate", event => {
    const screen = event.state?.screen;
    if (screens.includes(screen)) navigate(screen, false);
});

document.addEventListener("click", event => {
    const link = event.target.closest("[data-nav]");
    if (link && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
        event.preventDefault();
        navigate(link.dataset.nav);
        return;
    }
    const toggle = event.target.closest(".visibility");
    if (toggle) {
        const input = toggle.previousElementSibling;
        const visible = input.type === "password";
        input.type = visible ? "text" : "password";
        toggle.setAttribute("aria-pressed", String(visible));
        toggle.setAttribute("aria-label", visible ? "Hide password" : "Show password");
    }
    const provider = event.target.closest("[data-provider]");
    if (provider) event.preventDefault();
});

// Login uses a normal CSRF-protected form submission.
const preferenceField = document.getElementById("preferred-style");
try {
    const preferences = JSON.parse(localStorage.getItem("wearly.styles") || "[]");
    if (Array.isArray(preferences)) {
        preferenceField.value = preferences[0] || "";
        document.querySelector(".register-style").value = preferenceField.value;
    }
} catch { preferenceField.value = ""; }

document.querySelectorAll('[data-form="register"], [data-form="reset"]').forEach(form => {
    form.addEventListener("submit", event => {
        if (form.dataset.form === "register" && document.getElementById("register-password").value !== document.getElementById("confirm-password").value) {
            event.preventDefault();
            showNotice("Passwords do not match.");
        }
    });
});
