'use strict';
(() => {
    const script = document.currentScript;
    const root = new URL('../wearly-studio-v3/index.html', script.src);
    const $ = (s, parent = document) => parent.querySelector(s);
    const make = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text) node.textContent = text; return node; };
    const home = $('.wearly-home-avatar');
    if (home) {
        const url = new URL(root); url.searchParams.set('mode','portrait'); url.searchParams.set('v','3'); url.searchParams.set('account',home.dataset.account || 'guest-preview');
        try{const cached=localStorage.getItem('wearly-char:'+(home.dataset.account||'guest-preview')+':portrait');if(cached&&cached.startsWith('data:image/png;base64,')){const img=make('img','wearly-home-image');img.alt='';img.src=cached;home.replaceChildren(img);return;}}catch{}
        const portrait = make('iframe','wearly-home-portrait'); portrait.title='Your character portrait'; portrait.tabIndex=-1; portrait.setAttribute('aria-hidden','true');
        const seed = {}; for (const key of ['skin','hair_color','hair_style','face','eyes','beard','glasses','eye_shape','mouth','headphones']) if(home.dataset[key])seed[key]=home.dataset[key];
        window.addEventListener('message',event=>{if(event.origin!==location.origin||event.source!==portrait.contentWindow||!event.data)return;if(event.data.type==='wearly:hello')event.source.postMessage({type:'wearly:seed',state:seed},location.origin);if(event.data.type==='wearly:ready'){portrait.dataset.ready='true';const fallback=$('.wearly-home-initial',home);if(fallback)fallback.hidden=true;}});
        portrait.src=url.href;home.append(portrait);return;
    }
    const profile = $('.profile-shell');
    if (profile) {
        const content = $('.profile-content');
        const wrap = $('.character-wrap');
        const stage = $('.character-stage', wrap || profile);
        const photo = $('.face-thumb', wrap || profile);
        const original = $('#avatar-form');
        const account = profile.dataset.wearlyAccount || '';
        const editable = Boolean(account && original);
        const tabs = $('.profile-tabs');
        const current = new URL(location.href).searchParams.get('tab') || 'pieces';
        const scrollKey = 'wearly:profile-scroll';
        const scrollToTabs = () => { if(content) window.scrollTo(0, Math.max(0, content.getBoundingClientRect().top + window.scrollY - 12)); };
        if (tabs) tabs.addEventListener('click', event => {
            const link = event.target.closest('a'); if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
            try { sessionStorage.setItem(scrollKey, new URL(link.href).searchParams.get('tab') || 'pieces'); } catch {}
        });
        requestAnimationFrame(() => requestAnimationFrame(() => { let saved; try { saved = sessionStorage.getItem(scrollKey); sessionStorage.removeItem(scrollKey); } catch {} if (current === 'settings' || saved === current) scrollToTabs(); }));
        if (!wrap || !stage) return;
        const status = $('.wearly-card-status', stage);
        const card = make('iframe','wearly-3d-card'); card.title = 'Your 3D character'; card.tabIndex = -1;
        const cardURL = new URL(root); cardURL.searchParams.set('v','3'); cardURL.searchParams.set('account',account || 'guest-preview'); cardURL.searchParams.set('mode','card');
        const seed = {}; if(original) for (const [k,v] of new FormData(original)) if(k !== 'csrfmiddlewaretoken' && k !== 'action') seed[k]=v;
        let editor = null, frame = null, timer = null, suspended = false, updateDefaultPhoto = () => {};
        function setStatus(message){if(status){status.textContent=message;status.hidden=!message;}}
        function loadCard(){card.dataset.ready='false';setStatus('Loading your character…');card.src=cardURL.href;clearTimeout(timer);timer=setTimeout(()=>{if(card.dataset.ready!=='true')setStatus('3D unavailable. Tap edit to retry.');},12000);}
        stage.append(card);loadCard();
        function lockPage(){document.documentElement.classList.add('wearly-modal-open');}
        function unlockPage(){if(!document.querySelector('dialog[open].wearly-studio-dialog, dialog[open].wearly-profile-photo-dialog'))document.documentElement.classList.remove('wearly-modal-open');}
        function syncViewport(){if(!editor?.open)return;const height=window.visualViewport?.height||window.innerHeight;editor.style.setProperty('--wearly-viewport',`${Math.round(height)}px`);}
        if(editable && typeof HTMLDialogElement !== 'undefined'){
            editor=make('dialog','wearly-studio-dialog');editor.setAttribute('aria-label','Character Studio');
            const header=make('header');header.append(make('strong','','Character Studio'));
            const close=make('button','wearly-plus-close','×');close.type='button';close.setAttribute('aria-label','Close character studio');header.append(close);
            frame=make('iframe');frame.title='Character customization';editor.append(header,frame);document.body.append(editor);
            close.onclick=()=>editor.close();
            editor.addEventListener('close',()=>{frame.src='about:blank';suspended=false;unlockPage();loadCard();});
            window.addEventListener('resize',syncViewport);window.visualViewport?.addEventListener('resize',syncViewport);
        }
        function openStudio(){if(!editor||editor.open)return;suspended=true;clearTimeout(timer);card.dataset.ready='false';card.src='about:blank';setStatus('Character Studio open');const url=new URL(root);url.searchParams.set('v','3');url.searchParams.set('account',account);frame.src=url.href;editor.showModal();lockPage();syncViewport();}
        if(editable){
            document.addEventListener('click',event=>{const trigger=event.target.closest('[data-wearly-edit]');if(!trigger||trigger.disabled)return;event.preventDefault();event.stopImmediatePropagation();openStudio();},true);
            stage.addEventListener('click',event=>{if(!event.target.closest('a,button,iframe'))openStudio();});
        }
        window.addEventListener('message',event=>{
            if(event.origin!==location.origin||!event.data)return;
            const fromCard=event.source===card.contentWindow,fromEditor=frame&&event.source===frame.contentWindow;if(!fromCard&&!fromEditor)return;
            if(fromCard&&suspended)return;
            if(event.data.type==='wearly:hello')event.source.postMessage({type:'wearly:seed',state:seed},location.origin);
            if(event.data.type==='wearly:portrait'&&fromCard&&typeof event.data.image==='string'&&event.data.image.startsWith('data:image/png;base64,'))updateDefaultPhoto(event.data.image);
            if(event.data.type==='wearly:ready'&&fromCard){clearTimeout(timer);card.dataset.ready='true';setStatus('');}
            if(event.data.type==='wearly:unavailable'&&fromCard){clearTimeout(timer);card.dataset.ready='false';setStatus('3D unavailable on this device.');}
            if(event.data.type==='wearly:edit'&&fromCard)openStudio();
            if(event.data.type==='wearly:saved'&&fromEditor&&original){const next=event.data.state||{};for(const input of original.querySelectorAll('input[type=radio]'))if(next[input.name]===input.value)input.checked=true;editor.close();if([...original.querySelectorAll('fieldset')].every(field=>field.querySelector('input:checked')))original.submit();}
        });
        if(editable&&photo&&typeof HTMLDialogElement!=='undefined'){
            const photoKey='wearly-profile-photo:'+account;
            const image=$('img',photo),placeholder=$('.wearly-photo-initial',photo);
            let avatarPortrait='';try{avatarPortrait=localStorage.getItem('wearly-char:'+account+':portrait')||'';}catch{}
            function showPhoto(value){const display=value||avatarPortrait;if(image){image.hidden=!display;if(display)image.src=display;else image.removeAttribute('src');}if(placeholder)placeholder.hidden=Boolean(display);}
            updateDefaultPhoto=value=>{avatarPortrait=value;try{showPhoto(localStorage.getItem(photoKey)||'');}catch{showPhoto('');}};
            try{showPhoto(localStorage.getItem(photoKey)||'');}catch{}
            const dialog=make('dialog','wearly-profile-photo-dialog');dialog.setAttribute('aria-label','Edit profile photo');
            const title=make('h2','','Profile photo'),preview=make('img','wearly-photo-preview');preview.alt='Profile photo preview';preview.hidden=true;
            const picker=make('input');picker.type='file';picker.accept='image/*';picker.setAttribute('aria-label','Choose a profile photo');
            const note=make('p','','Choose a photo from your library. It is saved on this device only.');const error=make('p','wearly-photo-error');error.setAttribute('role','status');
            const footer=make('footer');const remove=make('button','wearly-photo-secondary','Remove'),cancel=make('button','wearly-photo-secondary','Cancel'),save=make('button','wearly-photo-save','Save photo');for(const b of [remove,cancel,save])b.type='button';footer.append(remove,cancel,save);dialog.append(title,preview,picker,note,error,footer);document.body.append(dialog);
            let pending='',generation=0;
            function previewPhoto(value){pending=value;preview.hidden=!value;if(value)preview.src=value;else preview.removeAttribute('src');}
            photo.addEventListener('click',()=>{generation++;picker.value='';error.textContent='';try{previewPhoto(localStorage.getItem(photoKey)||'');}catch{previewPhoto('');}save.disabled=false;dialog.showModal();lockPage();});
            picker.addEventListener('change',async()=>{const file=picker.files?.[0];if(!file)return;const token=++generation;save.disabled=true;error.textContent='';const url=URL.createObjectURL(file);try{const img=new Image();img.src=url;await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;if(img.complete&&img.naturalWidth)resolve();});if(token!==generation||!dialog.open)return;const canvas=document.createElement('canvas');canvas.width=canvas.height=480;const side=Math.min(img.naturalWidth,img.naturalHeight);canvas.getContext('2d').drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,0,0,480,480);previewPhoto(canvas.toDataURL('image/jpeg',.86));}catch{if(token===generation)error.textContent='Unable to open this image. Try a JPEG or PNG.';}finally{URL.revokeObjectURL(url);if(token===generation)save.disabled=false;}});
            remove.onclick=()=>{generation++;picker.value='';previewPhoto('');save.disabled=false;};cancel.onclick=()=>dialog.close();save.onclick=()=>{try{if(pending)localStorage.setItem(photoKey,pending);else localStorage.removeItem(photoKey);showPhoto(pending);dialog.close();}catch{error.textContent='Could not save the photo. Browser storage may be full.';}};dialog.addEventListener('close',()=>{generation++;unlockPage();});
        }
        const reset=[...document.querySelectorAll('form')].find(f=>f.querySelector('input[name=action][value=reset_avatar]'));
        if(reset&&account)document.addEventListener('submit',e=>{if(e.target!==reset||e.defaultPrevented)return;try{localStorage.removeItem('wearly-char:'+account);localStorage.removeItem('wearly-char:'+account+':background');localStorage.removeItem('wearly-char:'+account+':portrait');}catch{}});
    }
})();
