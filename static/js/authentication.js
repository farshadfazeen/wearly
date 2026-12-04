"use strict";
document.addEventListener("click", event => {
    const button = event.target.closest(".visibility");
    if (!button) return;
    const input = button.previousElementSibling;
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    button.setAttribute("aria-pressed", String(visible));
    button.setAttribute("aria-label", visible ? "Hide password" : "Show password");
});
try {
    const preferences = JSON.parse(localStorage.getItem("wearly.styles") || "[]");
    if (Array.isArray(preferences)) {
        document.querySelectorAll('input[name="preferred_style"]').forEach(field => { field.value = preferences[0] || ""; });
    }
} catch {}
