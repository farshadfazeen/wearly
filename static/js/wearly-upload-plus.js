'use strict';
(() => {
    if (typeof processPhoto !== 'function' || typeof state === 'undefined') return;
    const byId = id => document.getElementById(id);
    const make = (tag, text, cls) => {const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n};
    const button = (text, accent=false) => {const b=make('button',text,accent?'wearly-accent':'');b.type='button';return b};
    const queue=[];
    const label=make('p','','capture-note');label.setAttribute('role','status');
    byId('preview-panel').prepend(label);
    const valid=f=>f&&['image/jpeg','image/png','image/webp'].includes(f.type)&&f.size<=12*1024*1024;
    function update(){label.textContent=queue.length?`${queue.length} more photo${queue.length===1?'':'s'} queued. Review and upload each piece.`:'';label.hidden=!queue.length}
    function addFiles(files){const good=Array.from(files).filter(valid);if(!good.length){showError('Choose JPEG, PNG or WebP photos under 12 MB each.');return}queue.push(...good.slice(0,20));update();const next=queue.shift();update();processPhoto(next);if(good.length<files.length)showError('Some unsupported photos were skipped.')}
    window.WearlyUploadPlus={next(){if(!queue.length)return false;state.saving=false;byId('save').disabled=false;byId('save').textContent='Upload';const next=queue.shift();update();processPhoto(next);return true}};
    const gallery=byId('gallery');gallery.multiple=true;
    gallery.addEventListener('change',e=>{e.stopImmediatePropagation();const files=Array.from(gallery.files);gallery.value='';if(files.length&&!state.saving)addFiles(files)},true);
    byId('drop-zone').addEventListener('drop',e=>{e.preventDefault();e.stopImmediatePropagation();byId('drop-zone').classList.remove('dragging');if(!state.saving)addFiles(e.dataTransfer.files)},true);
    const tools=make('div','','wearly-upload-tools');const edit=button('Edit image',true),retry=button('Retry AI'),split=button('Crop another piece from photo');tools.append(edit,retry,split);byId('replace').after(tools);
    const dialog=make('dialog','','wearly-photo-dialog');dialog.setAttribute('aria-label','Edit garment image');const title=make('h2','Edit garment photo'),canvas=make('canvas'),sliders=make('div','','wearly-sliders'),footer=make('footer');
    dialog.append(title,canvas,make('p','Crop a garment, rotate, flip or adjust the lighting. Keep transparent pixels when present.'),sliders,footer);document.body.append(dialog);
    const fields={};const controls={left:['Crop left',0,45,0],right:['Crop right',0,45,0],top:['Crop top',0,45,0],bottom:['Crop bottom',0,45,0],brightness:['Brightness',50,150,100],contrast:['Contrast',50,150,100]};
    let source=null,rotation=0,flip=false,version='',snapshot=null;
    for(const [key,[name,min,max,value]] of Object.entries(controls)){const label=make('label',name),input=make('input');input.type='range';input.min=min;input.max=max;input.value=value;input.addEventListener('input',draw);label.append(input);sliders.append(label);fields[key]=input}
    const rotate=button('Rotate 90°'),mirror=button('Flip'),reset=button('Reset'),cancel=button('Cancel'),apply=button('Apply edit',true);footer.append(rotate,mirror,reset,cancel,apply);
    function resetControls(){for(const [k,values] of Object.entries(controls))fields[k].value=values[3];rotation=0;flip=false}
    function draw(){if(!source)return;const n=k=>Number(fields[k].value)/100;const sw=source.naturalWidth,sh=source.naturalHeight;const x=Math.floor(sw*n('left')),y=Math.floor(sh*n('top')),w=Math.max(1,Math.round(sw*(1-n('left')-n('right')))),h=Math.max(1,Math.round(sh*(1-n('top')-n('bottom'))));const scale=Math.min(1,1400/Math.max(w,h));const dw=Math.max(1,Math.round(w*scale)),dh=Math.max(1,Math.round(h*scale));canvas.width=rotation%180?dh:dw;canvas.height=rotation%180?dw:dh;const ctx=canvas.getContext('2d');ctx.translate(canvas.width/2,canvas.height/2);ctx.rotate(rotation*Math.PI/180);ctx.scale(flip?-1:1,1);if('filter' in ctx)ctx.filter=`brightness(${fields.brightness.value}%) contrast(${fields.contrast.value}%)`;ctx.drawImage(source,x,y,w,h,-dw/2,-dh/2,dw,dh)}
    rotate.onclick=()=>{rotation=(rotation+90)%360;draw()};mirror.onclick=()=>{flip=!flip;draw()};reset.onclick=()=>{resetControls();draw()};cancel.onclick=()=>dialog.close();
    edit.onclick=async()=>{if(state.saving||!state.original)return;version=state.imageVersion;snapshot=state.original;const url=version==='processed'?state.processedUrl:state.originalUrl;try{source=new Image();source.src=url;await source.decode();resetControls();draw();dialog.showModal()}catch{showError('Could not open this image for editing.')}};
    apply.onclick=()=>{apply.disabled=true;canvas.toBlob(blob=>{apply.disabled=false;if(!blob||state.saving||state.original!==snapshot)return;if(blob.size>12*1024*1024){showError('Edited image is too large.');return}const file=new File([blob],'edited-clothing.png',{type:'image/png'});if(version==='processed'){if(state.processedUrl)URL.revokeObjectURL(state.processedUrl);state.processed=file;state.processedUrl=URL.createObjectURL(file)}else{if(state.originalUrl)URL.revokeObjectURL(state.originalUrl);state.original=file;state.originalUrl=URL.createObjectURL(file);if(state.processedUrl)URL.revokeObjectURL(state.processedUrl);state.processed=null;state.processedUrl='';byId('processed-tab').disabled=true}selectImage(version);dialog.close()},'image/png')};
    dialog.addEventListener('close',()=>{source=null;snapshot=null;canvas.width=1;canvas.height=1});
    retry.onclick=()=>{if(state.saving||!state.original)return;if(!confirm('Retrying AI will refresh the clothing details. Continue?'))return;byId('skip-ai').checked=false;processPhoto(state.original)};
    split.onclick=()=>{if(!state.original||state.saving)return;if(queue.length>=20){showError('Review your existing queued photos first.');return}queue.unshift(state.original);update();showError('Another copy is queued. Crop this piece now, upload it, then crop the next piece.');edit.click()};
    for(const id of ['replace','back'])byId(id).addEventListener('click',e=>{if(queue.length&&!confirm('Clear the remaining photo queue?')){e.preventDefault();e.stopImmediatePropagation();return}queue.length=0;update()},true);
    // The existing app owns camera, AI endpoints, CSRF, validation, and database uploads.
    byId('skip-ai').checked=false;
    const captureNote=byId('capture-note');if(captureNote)captureNote.textContent='Choose one or several clothing photos. Review each piece before upload. AI needs the local models; fast upload remains available.';
})();
