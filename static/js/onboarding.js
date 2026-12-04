"use strict";

const screens = [...document.querySelectorAll("[data-step]")];
const options = [...document.querySelectorAll(".style-option input")];
const status = document.getElementById("status");
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
let step = 0;
let transitioning = false;

// Store preferences locally until account creation is implemented.
function readPreferences() {
    try {
        const values = JSON.parse(localStorage.getItem("wearly.styles") || "[]");
        return Array.isArray(values) ? values : [];
    } catch {
        return [];
    }
}

function savePreferences(values) {
    try {
        localStorage.setItem("wearly.styles", JSON.stringify(values));
        return true;
    } catch {
        return false;
    }
}

const saved = readPreferences();
options.forEach(option => {
    option.checked = saved.includes(option.value);
    option.addEventListener("change", () => {
        savePreferences(options.filter(item => item.checked).map(item => item.value));
        status.hidden = true;
    });
});

function navigate(next) {
    if (transitioning || next < 0 || next >= screens.length || next === step) return;
    const current = screens[step];
    current.hidden = true;
    screens[next].hidden = false;
    step = next;
    window.scrollTo(0, 0);

}

document.querySelectorAll("[data-next]").forEach(button => button.addEventListener("click", () => navigate(step + 1)));
document.querySelectorAll("[data-back]").forEach(button => button.addEventListener("click", () => navigate(step - 1)));

function finish(skip) {
    if (transitioning) return;
    transitioning = true;
    const values = skip ? [] : options.filter(option => option.checked).map(option => option.value);
    savePreferences(values);
    document.cookie = "wearly_onboarded=1; Path=/; Max-Age=31536000; SameSite=Lax";
    document.getElementById('finish').textContent = 'Opening Wearly…';
    window.location.assign('/login/');
}
document.getElementById('finish').addEventListener('click', () => finish(false));
document.getElementById('skip').addEventListener('click', () => finish(true));
