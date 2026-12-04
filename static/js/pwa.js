'use strict';

if ('serviceWorker' in navigator && window.isSecureContext) {
    window.addEventListener('load', () => navigator.serviceWorker.register('/service-worker.js').catch(() => {}));
}

(() => {
    const phone = () => Math.min(screen.width, screen.height) <= 600 &&
        (matchMedia('(any-pointer: coarse)').matches || /iPhone|iPod|Android.*Mobile/i.test(navigator.userAgent));
    const landscape = () => {
        if (typeof window.orientation === 'number') return Math.abs(window.orientation) === 90;
        if (screen.orientation?.type) return screen.orientation.type.startsWith('landscape');
        return matchMedia('(orientation: landscape)').matches;
    };
    const installed = () => matchMedia('(display-mode: standalone)').matches ||
        matchMedia('(display-mode: fullscreen)').matches || navigator.standalone === true;
    const root = document.documentElement;
    const rotate = document.createElement('dialog');
    rotate.className = 'wearly-rotate';
    rotate.id = 'wearly-rotate';
    rotate.setAttribute('aria-labelledby', 'wearly-rotate-title');
    rotate.setAttribute('aria-describedby', 'wearly-rotate-copy');
    rotate.innerHTML = `<div class="wearly-rotate__inner"><svg class="wearly-rotate__icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="3" width="10" height="18" rx="2"/><path d="M10 17h4M4 6a9 9 0 0 0 0 12M2 15l2 3 3-1M20 6a9 9 0 0 1 0 12m-3-11 3-1 2 3"/></svg><span class="wearly-rotate__brand">Wearly.</span><h2 id="wearly-rotate-title">Rotate your phone</h2><p id="wearly-rotate-copy">Turn your device upright to continue using Wearly.</p></div>`;
    rotate.addEventListener('cancel', event => event.preventDefault());
    document.body.append(rotate);

    let blocked = false;
    let fallback = [];
    let focusBefore = null;
    function update() {
        const next = phone() && landscape();
        if (next === blocked) return;
        blocked = next;
        root.classList.toggle('wearly-portrait-required', blocked);
        if (blocked) {
            focusBefore = document.activeElement;
            if (typeof rotate.showModal === 'function') {
                try { rotate.showModal(); } catch { rotate.setAttribute('open', ''); }
            } else rotate.setAttribute('open', '');
            let modal = false;
            try { modal = rotate.matches(':modal'); } catch {}
            if (!modal) {
                fallback = [...document.body.children].filter(el => el !== rotate && !el.inert);
                fallback.forEach(el => { el.inert = true; });
            }
        } else {
            if (typeof rotate.close === 'function') rotate.close();
            else rotate.removeAttribute('open');
            fallback.forEach(el => { el.inert = false; });
            fallback = [];
            if (focusBefore?.isConnected && !focusBefore.matches('input,textarea,select,[contenteditable]')) focusBefore.focus({preventScroll: true});
        }
        window.dispatchEvent(new CustomEvent('wearly:portrait', {detail: {blocked}}));
    }
    function requestPortrait() {
        if (phone() && installed() && screen.orientation?.lock) {
            try { Promise.resolve(screen.orientation.lock('portrait-primary')).catch(() => {}); } catch {}
        }
    }
    update();
    requestPortrait();
    screen.orientation?.addEventListener?.('change', update);
    window.addEventListener('orientationchange', update);
    window.addEventListener('resize', update, {passive: true});
    window.addEventListener('pageshow', update);
    window.addEventListener('pointerdown', requestPortrait, {once: true, passive: true});
})();

(()=>{let bar;function progress(){if(bar)return;bar=document.createElement('div');bar.className='wearly-navigation-progress';bar.setAttribute('aria-hidden','true');document.body.append(bar);setTimeout(()=>{bar?.remove();bar=null;},4000);}document.addEventListener('click',event=>{const a=event.target.closest('a[href]');if(!a||event.defaultPrevented||event.ctrlKey||event.metaKey||event.shiftKey||a.target||a.hasAttribute('download'))return;try{const target=new URL(a.href,location.href);if(target.origin===location.origin&&(target.pathname!==location.pathname||target.search!==location.search))progress();}catch{} });document.addEventListener('submit',event=>{if(!event.defaultPrevented)progress();});window.addEventListener('pageshow',()=>{bar?.remove();bar=null;});})();