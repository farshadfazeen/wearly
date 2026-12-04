'use strict';
/* Camera frame and PNG clipping share the same SVG path and viewport. */
window.WearlyCameraV3 = (() => {
    const modes = {
        body: {label:'Tops',path:'M95 34 45 59 17 117 60 140 75 112 75 282 185 282 185 112 200 140 243 117 215 59 165 34Q130 79 95 34Z'},
        legs: {label:'Bottoms',path:'M67 25H193L225 290H153L130 120 107 290H35Z'},
        shoes: {label:'Shoes',path:'M41 148Q45 104 71 94L103 110 129 149 158 167 208 186Q239 195 235 225L228 239H30Q16 233 22 210L33 183Z'},
        watch: {label:'Watches',path:'M103 19H157L164 100Q198 119 198 160Q198 201 164 220L157 301H103L96 220Q62 201 62 160Q62 119 96 100Z'},
        bag: {label:'Bags',path:'M59 95H84V77Q84 32 130 32Q176 32 176 77V95H201Q218 95 221 116L235 266Q235 284 217 284H43Q25 284 25 266L39 116Q42 95 59 95ZM102 95H158V77Q158 50 130 50Q102 50 102 77Z'},
        hat: {label:'Headwear',path:'M45 178Q38 79 130 70Q215 75 212 175L243 204Q252 223 212 233Q143 254 28 232Q12 221 24 204Z'},
        accessory: {label:'Accessories',path:'M48 48Q130 29 212 48L229 266Q130 295 31 266Z'}
    };
    const get = id => document.getElementById(id);
    function render(mode) {
        const shape=modes[mode]||modes.body;
        get('wearly-guide-shape').setAttribute('d',shape.path);
        get('wearly-guide-shade').setAttribute('d','M0 0H260V320H0Z '+shape.path);
        get('camera-hint').textContent='Fit one '+shape.label.toLowerCase().replace('tops','top').replace('bottoms','bottom').replace('shoes','shoe').replace('watches','watch').replace('bags','bag').replace('accessories','accessory')+' inside the outline';
    }
    async function capture(video,mode) {
        const frame=get('camera-frame').getBoundingClientRect(),svg=get('wearly-capture-svg').getBoundingClientRect();
        if(!frame.width||!frame.height||!video.videoWidth||!video.videoHeight)throw Error('Camera is not ready.');
        const scale=Math.min(1,1400/Math.max(frame.width,frame.height));
        // CSS video uses object-fit: cover. Use identical center crop.
        const ratio=frame.width/frame.height,vw=video.videoWidth,vh=video.videoHeight,cw=Math.min(vw,vh*ratio),ch=Math.min(vh,vw/ratio);
        const pixelScale=Math.min(3,1400/Math.max(frame.width,frame.height),Math.max(1,vw/frame.width));
        const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(frame.width*pixelScale));canvas.height=Math.max(1,Math.round(frame.height*pixelScale));
        const sx=canvas.width/frame.width,sy=canvas.height/frame.height;
        const fit=Math.min(svg.width/260,svg.height/320),ox=svg.left-frame.left+(svg.width-260*fit)/2,oy=svg.top-frame.top+(svg.height-320*fit)/2;
        const ctx=canvas.getContext('2d');if(!ctx||typeof Path2D==='undefined')throw Error('Guided capture is unavailable in this browser.');
        ctx.setTransform(sx*fit,0,0,sy*fit,sx*ox,sy*oy);ctx.clip(new Path2D((modes[mode]||modes.body).path),'evenodd');ctx.setTransform(1,0,0,1,0,0);
        ctx.drawImage(video,(vw-cw)/2,(vh-ch)/2,cw,ch,0,0,canvas.width,canvas.height);
        const bounds=get('wearly-guide-shape').getBBox();const x=Math.max(0,Math.floor((ox+bounds.x*fit)*sx)),y=Math.max(0,Math.floor((oy+bounds.y*fit)*sy));const w=Math.min(canvas.width-x,Math.ceil(bounds.width*fit*sx)+2),h=Math.min(canvas.height-y,Math.ceil(bounds.height*fit*sy)+2);
        if(w<1||h<1)throw Error('Guide is not visible.');const out=document.createElement('canvas');out.width=w;out.height=h;out.getContext('2d').drawImage(canvas,x,y,w,h,0,0,w,h);
        const blob=await new Promise(resolve=>out.toBlob(resolve,'image/png'));if(!blob)throw Error('Could not capture the photo.');return new File([blob],`wearly-${mode}.png`,{type:'image/png'});
    }
    return {modes,render,capture};
})();
