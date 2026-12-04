"use strict";
const next=document.querySelector('.splash-continue').href;
let moved=false;function proceed(){if(moved)return;moved=true;location.replace(next);}
setTimeout(proceed,matchMedia('(prefers-reduced-motion: reduce)').matches?0:850);
