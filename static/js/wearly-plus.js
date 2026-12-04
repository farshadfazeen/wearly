'use strict';
(() => {
    const script = document.currentScript;
    const root = new URL('../wearly-studio/index.html', script.src);
    const $ = (s, parent = document) => parent.querySelector(s);
    const make = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text) node.textContent = text; return node; };
    const profile = $('.profile-shell');
    if (profile) {
        const content = $('.profile-content');
        const identity = $('.profile-identity');
        const wrap = $('.character-wrap');
        const face = $('.face-thumb');
        if (wrap && face) wrap.append(face);
        const edit = $('.character-edit');
        if (edit) { edit.setAttribute('aria-label', 'Customize character'); edit.title = 'Customize character'; }
        const scrollKey = 'wearly:profile-scroll';
        const tabs = $('.profile-tabs');
        const current = new URL(location.href).searchParams.get('tab') || 'pieces';
        const scrollToTabs = (offset = 0) => { if (!content) return; const top = content.getBoundingClientRect().top + window.scrollY + offset; window.scrollTo(0, Math.max(0, top)); };
        if (tabs) tabs.addEventListener('click', event => {
            const link = event.target.closest('a'); if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
            try { sessionStorage.setItem(scrollKey, JSON.stringify({tab: new URL(link.href).searchParams.get('tab'), offset: -14})); } catch {}
        });
        const restore = () => { try { const raw = sessionStorage.getItem(scrollKey); sessionStorage.removeItem(scrollKey); const saved = raw && JSON.parse(raw); if (current === 'settings') scrollToTabs(-14); else if (saved?.tab === current) scrollToTabs(saved.offset); } catch { if (current === 'settings') scrollToTabs(-14); } };
        requestAnimationFrame(() => requestAnimationFrame(restore));
        const account = profile.dataset.wearlyAccount;
        const original = $('#avatar-form');
        if (!account || !original || !wrap || !identity || typeof HTMLDialogElement === 'undefined') return;
        const summary = $('.profile-summary');
        const stat = (number, label) => { const node = make('div'); node.append(make('strong','',String(number)), make('span','',label)); return node; };
        const favoriteCount = profile.dataset.wearlyFavorites;
        const laundryCount = profile.dataset.wearlyLaundry;
        const wearStreak = profile.dataset.wearlyStreak;
        if (summary) { if (favoriteCount !== undefined) summary.append(stat(favoriteCount,'Favourites')); if (laundryCount !== undefined) summary.append(stat(laundryCount,'Laundry')); if (wearStreak !== undefined) summary.append(stat(wearStreak,'Day wear streak')); }
        const stage = $('.character-stage', wrap);
        const card = make('iframe','wearly-3d-card'); card.title = 'Your 3D character';
        const cardURL = new URL(root); cardURL.searchParams.set('account',account); cardURL.searchParams.set('mode','card');
        if (stage) { card.src = cardURL.href; stage.append(card); }
        const dialog = make('dialog','wearly-studio-dialog');
        const header = make('header'); const label = make('strong','','Character Studio'); const close = make('button','wearly-plus-close','×'); close.type='button'; close.setAttribute('aria-label','Close character studio'); header.append(label,close);
        const frame = make('iframe'); frame.title='Edit your character: pose, background and appearance';
        dialog.append(header,frame); document.body.append(dialog); close.onclick=()=>dialog.close();
        let seed = {}; for (const [k,v] of new FormData(original)) if(k !== 'csrfmiddlewaretoken' && k !== 'action') seed[k]=v;
        function openStudio(){ if(dialog.open)return; const url=new URL(root); url.searchParams.set('account',account); frame.src=url.href; dialog.showModal(); }
        dialog.addEventListener('close',()=>{frame.removeAttribute('src');if(card.contentWindow)card.contentWindow.postMessage({type:'wearly:refresh'},location.origin)});
        document.addEventListener('click',event=>{const trigger=event.target.closest('[data-open="avatar-editor"]');if(!trigger||trigger.disabled)return;event.preventDefault();event.stopImmediatePropagation();openStudio()},true);
        if(stage)stage.addEventListener('click',event=>{if(!event.target.closest('a,button,iframe'))openStudio()});
        window.addEventListener('message',event=>{
            if(event.origin!==location.origin||!event.data)return;
            const fromCard=event.source===card.contentWindow,fromEditor=event.source===frame.contentWindow;if(!fromCard&&!fromEditor)return;
            if(event.data.type==='wearly:ready'){event.source.postMessage({type:'wearly:seed',state:seed},location.origin);if(fromCard)card.dataset.ready='true'}
            if(event.data.type==='wearly:unavailable'){if(fromCard)card.dataset.ready='false';if(fromEditor){dialog.close();const legacy=$('#avatar-editor');if(legacy&&!legacy.open)legacy.showModal()}}
            if(event.data.type==='wearly:edit'&&fromCard)openStudio();
            if(event.data.type==='wearly:saved'&&fromEditor){
                const next=event.data.state||{};
                // Send only server-supported legacy options. New 3D fields remain local.
                for(const input of original.querySelectorAll('input[type=radio]'))if(next[input.name]===input.value)input.checked=true;
                dialog.close();if(original.reportValidity())original.requestSubmit();
            }
        });
        // Reset only this account's local studio settings if the existing reset is submitted.
        const reset = [...document.querySelectorAll('form')].find(f=>f.querySelector('input[name=action][value=reset_avatar]'));
        if(reset)reset.addEventListener('submit',e=>{if(e.defaultPrevented)return;try{localStorage.removeItem('wearly-char:'+account);localStorage.removeItem('wearly-char:'+account+':background')}catch{}});
    }
    const shortcuts = $('.wardrobe-shell > .wardrobe-collection-bar');
    const category = $('.wardrobe-shell > .category-scroll');
    if(shortcuts&&category)category.after(shortcuts);
    const heading = $('.detail-shell .item-heading');
    const actions = $('.detail-shell .detail-content > .detail-toggles');
    if(heading&&actions){actions.classList.add('wearly-mini-actions');for(const button of actions.querySelectorAll('button')){const title=button.querySelector('span')?.textContent||button.dataset.action;button.setAttribute('aria-label',title);button.title=title}heading.append(actions)}
    const colors={black:'#171717',white:'#fff',gray:'#888',grey:'#888',red:'#c62828',orange:'#f24a08',yellow:'#e8be36',green:'#348551',blue:'#397cc5',navy:'#233451',brown:'#795039',beige:'#d4bc9d',cream:'#f1e3c9',pink:'#ed9ebd',purple:'#8152ad',maroon:'#762b40',olive:'#6f7940',teal:'#27878a',silver:'#bfc3c7',gold:'#c4a449',multicolor:'conic-gradient(red,yellow,green,blue,red)',multicolour:'conic-gradient(red,yellow,green,blue,red)'};
    for(const dt of document.querySelectorAll('.detail-shell .item-fields dt'))if(dt.textContent.trim()==='Colour'){const dd=dt.nextElementSibling;if(!dd)continue;const text=dd.textContent;dd.replaceChildren();for(const value of text.split(',').map(s=>s.trim())){if(!value)continue;const dot=make('span','wearly-colour-dot');dot.style.background=colors[value.toLowerCase()]||'#ddd';dot.setAttribute('aria-label',value);dot.title=value;dd.append(dot,make('span','sr-only',value))}}
})();
