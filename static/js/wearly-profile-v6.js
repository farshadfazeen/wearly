'use strict';
(() => {
    const script = document.currentScript;
    const root = new URL('../wearly-studio-v6/index.html', script.src);
    const $ = (s, parent = document) => parent.querySelector(s);
    const make = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text) node.textContent = text; return node; };
    let pageToastTimer = null;
    function showPageToast(message, kind='ok') {
        let toast = document.querySelector('.wearly-page-toast');
        if (!toast) {
            toast = make('div', 'wearly-page-toast');
            toast.setAttribute('role', 'status');
            document.body.append(toast);
        }
        toast.textContent = message;
        toast.dataset.kind = kind;
        toast.classList.add('on');
        clearTimeout(pageToastTimer);
        pageToastTimer = setTimeout(() => toast.classList.remove('on'), 2200);
    }
    const home = $('.wearly-home-avatar');
    if (home) {
        const url = new URL(root); url.searchParams.set('mode','portrait'); url.searchParams.set('v','6'); url.searchParams.set('account',home.dataset.account || 'guest-preview');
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
        const scrollToTabs = () => { if(content)content.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}); };
        if (tabs) tabs.addEventListener('click', event => {
            const link = event.target.closest('a'); if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
            try { sessionStorage.setItem(scrollKey, new URL(link.href).searchParams.get('tab') || 'pieces'); } catch {}
        });
        requestAnimationFrame(() => requestAnimationFrame(() => { let saved; try { saved = sessionStorage.getItem(scrollKey); sessionStorage.removeItem(scrollKey); } catch {} if (current !== 'pieces' || saved === current) scrollToTabs(); }));
        if (!wrap || !stage) return;
        const status = $('.wearly-card-status', stage);
        const card = make('iframe','wearly-3d-card'); card.title = 'Your 3D character'; card.tabIndex = -1;
        const cardURL = new URL(wrap.dataset.studioUrl || root,location.href); cardURL.searchParams.set('v','6'); cardURL.searchParams.set('account',account || 'guest-preview'); cardURL.searchParams.set('mode','card');
        const seed = {}; if(original) for (const [k,v] of new FormData(original)) if(k !== 'csrfmiddlewaretoken' && k !== 'action') seed[k]=v;
        let authoritative=false, renderedState=null;
        try {const saved=JSON.parse(document.getElementById('wearly-studio-state')?.textContent||'{}'); if(saved&&Object.keys(saved).length){Object.assign(seed,saved);authoritative=true;}} catch {}
        function seedMessage(){return {type:'wearly:seed',state:seed,authoritative};}
        async function postStudio(action,state){
            const data=new FormData();data.set('csrfmiddlewaretoken',original.querySelector('[name=csrfmiddlewaretoken]').value);data.set('action',action);data.set('studio_state',JSON.stringify(state));
            const response=await fetch(location.pathname,{method:'POST',body:data,credentials:'same-origin',headers:{Accept:'application/json'},cache:'no-store'});
            if(!(response.headers.get('content-type')||'').includes('application/json'))throw new Error(`Could not save (HTTP ${response.status}). Check your login and server deployment.`);
            const result=await response.json();if(!response.ok||!result.saved)throw new Error(result.error||'Could not save character.');return result;
        }
        function acceptState(state){Object.assign(seed,state);authoritative=true;try{localStorage.setItem('wearly-char:'+account,JSON.stringify(state));localStorage.removeItem('wearly-char:'+account+':portrait');}catch{}}

        let editor = null, frame = null, timer = null, suspended = false, saving = false, updateDefaultPhoto = () => {};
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
            close.onclick=()=>{if(!saving)editor.close();};editor.addEventListener('cancel',e=>{if(saving)e.preventDefault();});
            editor.addEventListener('close',()=>{frame.src='about:blank';suspended=false;unlockPage();loadCard();});
            window.addEventListener('resize',syncViewport);window.visualViewport?.addEventListener('resize',syncViewport);
        }
        function openStudio(){if(!editor||editor.open)return;suspended=true;clearTimeout(timer);card.dataset.ready='false';card.src='about:blank';setStatus('Character Studio open');const url=new URL(wrap.dataset.studioUrl || root,location.href);url.searchParams.set('v','6');url.searchParams.set('account',account);frame.src=url.href;editor.showModal();lockPage();syncViewport();}
        if(editable){
            document.addEventListener('click',event=>{const trigger=event.target.closest('[data-wearly-edit]');if(!trigger||trigger.disabled)return;event.preventDefault();event.stopImmediatePropagation();openStudio();},true);
            stage.addEventListener('click',event=>{if(!event.target.closest('a,button,iframe'))openStudio();});
        }
        window.addEventListener('message',event=>{
            if(event.origin!==location.origin||!event.data)return;
            const fromCard=event.source===card.contentWindow,fromEditor=frame&&event.source===frame.contentWindow;if(!fromCard&&!fromEditor)return;
            if(fromCard&&suspended)return;
            if(event.data.type==='wearly:hello')event.source.postMessage(seedMessage(),location.origin);
            if(event.data.type==='wearly:portrait'&&fromCard&&typeof event.data.image==='string'&&event.data.image.startsWith('data:image/png;base64,'))updateDefaultPhoto(event.data.image);
            if(event.data.type==='wearly:ready'&&fromCard){renderedState=event.data.state||null;clearTimeout(timer);card.dataset.ready='true';setStatus('');}
            if(event.data.type==='wearly:unavailable'&&fromCard){clearTimeout(timer);card.dataset.ready='false';setStatus('3D unavailable on this device.');}
            if(event.data.type==='wearly:edit'&&fromCard)openStudio();
            if(event.data.type==='wearly:saved'&&fromEditor&&original&&!saving){saveCharacter(event.data.state||{});}
        });
        async function saveCharacter(next){
            saving=true;const closeButton=editor.querySelector('.wearly-plus-close');closeButton.disabled=true;
            try{
                const result=await postStudio('studio_save',next);
                acceptState(result.state);
                frame.contentWindow?.postMessage({type:'wearly:save-ok'},location.origin);
                editor.close();showPageToast('Character saved successfully');
            }catch(error){showPageToast(error.message || 'Could not save character.', 'error');frame.contentWindow?.postMessage({type:'wearly:save-error',message:error.message},location.origin);}
            finally{saving=false;closeButton.disabled=false;}
        }
        if(editable&&photo&&typeof HTMLDialogElement!=='undefined'){
            const photoKey='wearly-profile-photo:'+account;
            const image=$('img',photo),placeholder=$('.wearly-photo-initial',photo);
            let avatarPortrait='';if(!authoritative)try{avatarPortrait=localStorage.getItem('wearly-char:'+account+':portrait')||'';}catch{}
            function showPhoto(value){const display=value||avatarPortrait;if(image){image.hidden=!display;if(display)image.src=display;else image.removeAttribute('src');}if(placeholder)placeholder.hidden=Boolean(display);}
            updateDefaultPhoto=value=>{avatarPortrait=value;try{showPhoto(localStorage.getItem(photoKey)||'');}catch{showPhoto('');}};
            try{showPhoto(localStorage.getItem(photoKey)||'');}catch{}
            const dialog=make('dialog','wearly-profile-photo-dialog');dialog.setAttribute('aria-label','Edit profile photo');
            const title=make('h2','','Profile photo'),preview=make('img','wearly-photo-preview');preview.alt='Profile photo preview';preview.hidden=true;
            const picker=make('input');picker.type='file';picker.accept='image/*';picker.setAttribute('aria-label','Choose a profile photo');
            const poseKey='wearly-char:'+account+':portrait-pose';
            const poseLabel=make('label','','Character portrait pose'),poseSelect=make('select');
            for(const [value,label] of [['relaxed','Natural'],['arms crossed','Arms crossed'],['street style','Street style'],['over shoulder','Over shoulder'],['thinking','Thoughtful'],['peace','Peace']]){const opt=make('option','',label);opt.value=value;poseSelect.append(opt);}poseLabel.append(poseSelect);
            const portraitPreview=make('iframe','wearly-portrait-frame');portraitPreview.title='Portrait pose preview';portraitPreview.hidden=true;
            function showPortraitPreview(){portraitPreview.hidden=Boolean(pending);if(pending){portraitPreview.src='about:blank';return;}const u=new URL(cardURL);u.searchParams.set('mode','portrait');u.searchParams.set('portraitPose',poseSelect.value);portraitPreview.src=u.href;}
            window.addEventListener('message',event=>{if(event.origin===location.origin&&event.source===portraitPreview.contentWindow&&event.data?.type==='wearly:hello')event.source.postMessage(seedMessage(),location.origin);});
            poseSelect.onchange=()=>{generation++;picker.value='';save.disabled=false;previewPhoto('');showPortraitPreview();};
            const note=make('p','','Choose a character portrait pose or upload a photo.');const error=make('p','wearly-photo-error');error.setAttribute('role','status');
            const footer=make('footer');const remove=make('button','wearly-photo-secondary','Remove'),cancel=make('button','wearly-photo-secondary','Cancel'),save=make('button','wearly-photo-save','Save photo');for(const b of [remove,cancel,save])b.type='button';footer.append(remove,cancel,save);dialog.append(title,preview,portraitPreview,poseLabel,picker,note,error,footer);document.body.append(dialog);
            let pending='',generation=0;
            function previewPhoto(value){pending=value;preview.hidden=!value;if(value){preview.src=value;portraitPreview.hidden=true;portraitPreview.src='about:blank';}else preview.removeAttribute('src');}
            photo.addEventListener('click',()=>{generation++;picker.value='';error.textContent='';try{previewPhoto(localStorage.getItem(photoKey)||'');}catch{previewPhoto('');}save.disabled=false;try{poseSelect.value=seed.portrait_pose||localStorage.getItem(poseKey)||'relaxed';}catch{}dialog.showModal();lockPage();showPortraitPreview();});
            picker.addEventListener('change',async()=>{const file=picker.files?.[0];if(!file)return;const token=++generation;save.disabled=true;error.textContent='';const url=URL.createObjectURL(file);try{const img=new Image();img.src=url;await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;if(img.complete&&img.naturalWidth)resolve();});if(token!==generation||!dialog.open)return;const canvas=document.createElement('canvas');canvas.width=canvas.height=480;const side=Math.min(img.naturalWidth,img.naturalHeight);canvas.getContext('2d').drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,0,0,480,480);previewPhoto(canvas.toDataURL('image/jpeg',.86));}catch{if(token===generation)error.textContent='Unable to open this image. Try a JPEG or PNG.';}finally{URL.revokeObjectURL(url);if(token===generation)save.disabled=false;}});
            remove.onclick=()=>{generation++;picker.value='';previewPhoto('');showPortraitPreview();save.disabled=false;};cancel.onclick=()=>dialog.close();save.onclick=async()=>{save.disabled=true;error.textContent='';try{const result=await postStudio('studio_portrait',{...(!authoritative&&renderedState?renderedState:{}),portrait_pose:poseSelect.value});acceptState(result.state);try{if(pending)localStorage.setItem(photoKey,pending);else localStorage.removeItem(photoKey);localStorage.setItem(poseKey,poseSelect.value);}catch{if(pending)throw new Error('Portrait pose saved, but your browser could not store the uploaded photo.');}showPhoto(pending);dialog.close();if(!pending)card.contentWindow?.postMessage({type:'wearly:portrait-refresh',pose:poseSelect.value},location.origin);showPageToast('Profile photo updated');}catch(e){error.textContent=e.message;}finally{save.disabled=false;}};dialog.addEventListener('close',()=>{generation++;portraitPreview.src='about:blank';unlockPage();});
        }
        const reset=[...document.querySelectorAll('form')].find(f=>f.querySelector('input[name=action][value=reset_avatar]'));
        if(reset&&account)document.addEventListener('submit',e=>{if(e.target!==reset||e.defaultPrevented)return;try{localStorage.removeItem('wearly-char:'+account);localStorage.removeItem('wearly-char:'+account+':background');localStorage.removeItem('wearly-char:'+account+':portrait');localStorage.removeItem('wearly-char:'+account+':portrait-pose');}catch{}});
    }
})();
