"use strict";

function updateAnimationState() {
    document.querySelector(".splash-screen")?.classList.toggle(
        "animations-paused", document.hidden
    );
}

document.addEventListener("visibilitychange", updateAnimationState);
updateAnimationState();

// Allow the existing introduction animation to finish before navigation.
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
window.setTimeout(() => window.location.replace("/start/"), reducedMotion ? 300 : 3500);
