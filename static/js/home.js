"use strict";

const form = document.getElementById("recommendation-form");
const results = document.getElementById("recommendation-results");
const status = document.getElementById("recommendation-status");

if (form && results && status) {
    form.addEventListener("submit", async event => {
        event.preventDefault();
        const button = form.querySelector('button[type="submit"]');
        const data = new FormData(form);
        data.set("visual", "1");
        button.disabled = true;
        status.textContent = "Finding your next look…";
        status.hidden = false;
        results.setAttribute("aria-busy", "true");
        try {
            const response = await fetch(form.action, {
                method: "POST", body: data, credentials: "same-origin"
            });
            if (response.status === 401 || response.redirected) {
                window.location.assign("/login/");
                return;
            }
            if (!response.ok) throw new Error("Recommendation request failed");
            results.innerHTML = await response.text();
            status.hidden = true;
        } catch {
            status.textContent = "Couldn't refresh your looks. Please try again.";
        } finally {
            button.disabled = false;
            results.removeAttribute("aria-busy");
        }
    });
}
