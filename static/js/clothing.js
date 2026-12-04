'use strict';

const app = document.getElementById('clothing-app');
const el = (id) => document.getElementById(id);
const categories = JSON.parse(el('category-data').textContent);
const desktop = window.matchMedia('(min-width: 900px) and (min-height: 601px), (min-width: 900px) and (pointer: fine)');
const camera = el('camera');
const form = el('details-form');
const state = {
    screen: 'capture',
    guide: 'body',
    facing: 'environment',
    stream: null,
    cameraVersion: 0,
    requestVersion: 0,
    controller: null,
    original: null,
    processed: null,
    originalUrl: '',
    processedUrl: '',
    imageVersion: 'original',
    saving: false,
};

function showError(message = '') {
    el('error').textContent = message;
    el('error').hidden = !message;
    if (message) el('error').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}

function showScreen(screen) {
    state.screen = screen;
    for (const name of ['capture', 'processing', 'preview']) {
        el(`${name}-panel`).hidden = name !== screen;
    }
    el('page-title').textContent = screen === 'preview' ? 'Preview' : 'Add clothing';
    el('step-label').textContent = screen === 'preview' ? '02 / 02' : '01 / 02';
    showError();
    window.scrollTo({ top: 0, behavior: 'instant' });
}

function portraitBlocked() {
    return document.documentElement.classList.contains('wearly-portrait-required');
}

function stopCamera() {
    state.cameraVersion += 1;
    if (state.stream) state.stream.getTracks().forEach((track) => track.stop());
    state.stream = null;
    camera.srcObject = null;
    camera.hidden = true;
    el('camera-idle').hidden = false;
    el('camera-guide').hidden = true;
    el('flip').disabled = true;
}

async function startCamera() {
    if (desktop.matches || portraitBlocked() || state.screen !== 'capture' || document.hidden) return;
    stopCamera();
    if (!navigator.mediaDevices?.getUserMedia) return;
    const version = state.cameraVersion;
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: { facingMode: { ideal: state.facing }, width: { ideal: 1280 }, height: { ideal: 1280 } },
        });
        if (version !== state.cameraVersion || state.screen !== 'capture' || desktop.matches || portraitBlocked() || document.hidden) {
            stream.getTracks().forEach((track) => track.stop());
            return;
        }
        state.stream = stream;
        camera.srcObject = stream;
        await camera.play();
        if (version !== state.cameraVersion) return;
        camera.hidden = false;
        el('camera-idle').hidden = true;
        el('camera-guide').hidden = false;
        el('flip').disabled = false;
    } catch {
        if (version === state.cameraVersion) stopCamera();
    }
}

function setGuide(guide) {
    state.guide = guide;
    for (const button of document.querySelectorAll('[data-guide]')) {
        const active = button.dataset.guide === guide;
        button.classList.toggle('active', active);
        button.setAttribute('aria-pressed', String(active));
    }
    el('body-guide').hidden = guide !== 'body';
    el('legs-guide').hidden = guide !== 'legs';
}

function clearPhoto() {
    for (const url of [state.originalUrl, state.processedUrl]) {
        if (url) URL.revokeObjectURL(url);
    }
    state.original = null;
    state.processed = null;
    state.originalUrl = '';
    state.processedUrl = '';
    el('preview-image').removeAttribute('src');
    el('processing-image').removeAttribute('src');
}

function cancelProcessing() {
    state.requestVersion += 1;
    state.controller?.abort();
    state.controller = null;
}

function returnToCapture() {
    if (state.saving) return;
    cancelProcessing();
    clearPhoto();
    form.reset();
    setTypes('');
    showScreen('capture');
    startCamera();
}

function setTypes(category, selected = '') {
    const field = el('subcategory');
    field.replaceChildren(new Option('Select type', ''));
    for (const type of categories[category] || []) field.add(new Option(type, type));
    field.value = selected;
    if ((categories[category] || []).length === 1 && !field.value) field.selectedIndex = 1;
}

function setValue(id, value) {
    const field = el(id);
    field.value = value || '';
}

function updateSummary() {
    el('detected-summary').textContent = [el('subcategory').value, el('primary_color').value, el('secondary_color').value, el('style').value, el('occasion').value].filter(Boolean).join(' · ');
}

function updateName() {
    const generated = [el('primary_color').value, el('subcategory').value].filter(Boolean).join(' ');
    if (!el('name').value || el('name').dataset.auto === 'true') {
        el('name').value = generated;
        el('name').dataset.auto = 'true';
    }
    updateSummary();
}

function selectImage(version) {
    state.imageVersion = version === 'processed' && state.processed ? 'processed' : 'original';
    el('preview-image').src = state.imageVersion === 'processed' ? state.processedUrl : state.originalUrl;
    el('processed-tab').setAttribute('aria-pressed', String(state.imageVersion === 'processed'));
    el('original-tab').setAttribute('aria-pressed', String(state.imageVersion === 'original'));
}

function showPreview(details = {}, status = {}) {
    form.reset();
    setValue('category', details.category);
    setTypes(el('category').value, details.subcategory);
    for (const field of ['name', 'brand', 'primary_color', 'secondary_color', 'style', 'occasion']) setValue(field, details[field]);
    el('name').dataset.auto = 'true';
    if (!el('name').value) updateName();
    el('attributes').open = !el('subcategory').value || !el('primary_color').value;
    el('review-note').hidden = Boolean(status.background && status.classification);
    el('processed-tab').disabled = !state.processed;
    selectImage(state.processed && status.background ? 'processed' : 'original');
    updateSummary();
    showScreen('preview');
}

function decodeProcessed(encoded, mime) {
    const text = atob(encoded);
    const bytes = Uint8Array.from(text, (character) => character.charCodeAt(0));
    return new Blob([bytes], { type: mime === 'image/webp' ? 'image/webp' : 'image/png' });
}

async function compactPhoto(file) {
    if (file.size <= 650 * 1024) return file;
    const url = URL.createObjectURL(file);
    try {
        const image = new Image();
        image.src = url;
        await image.decode();
        if (image.naturalWidth * image.naturalHeight > 30000000) return file;
        const scale = Math.min(1, 1280 / Math.max(image.naturalWidth, image.naturalHeight));
        const canvas = document.createElement('canvas');
        canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
        canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
        canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/webp', 0.86));
        return blob && blob.type === 'image/webp' && blob.size < file.size
            ? new File([blob], 'clothing.webp', { type: blob.type }) : file;
    } catch {
        return file;
    } finally {
        URL.revokeObjectURL(url);
    }
}

async function readResponse(response) {
    let result;
    try {
        result = await response.json();
    } catch {
        throw new Error('Unable to complete the request. Please try again.');
    }
    if (!response.ok) {
        const errors = Object.values(result.errors || {}).flat().map((entry) => entry.message);
        throw new Error(errors.join(' ') || result.error || 'Please try again.');
    }
    return result;
}

function csrfToken() {
    return form.elements.csrfmiddlewaretoken.value;
}

async function processPhoto(file, guide = '') {
    if (state.saving || !file) return;
    if (file.size > 12 * 1024 * 1024 || !['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) {
        showError('Choose a JPG, PNG or WebP image under 12 MB.');
        return;
    }
    cancelProcessing();
    clearPhoto();
    stopCamera();
    state.original = file;
    state.originalUrl = URL.createObjectURL(file);
    el('processing-image').src = state.originalUrl;
    showScreen('processing');
    const version = state.requestVersion;
    if (el('skip-ai').checked) { showPreview(); return; }
    state.controller = new AbortController();
    const controller = state.controller;
    const timeout = setTimeout(() => controller.abort(), 25000);
    try {
        const compact = await compactPhoto(file);
        if (version !== state.requestVersion) return;
        const data = new FormData();
        data.append('image', compact, compact.name || 'capture.jpg');
        data.append('guide', guide);
        const response = await fetch(app.dataset.process, {
            method: 'POST', headers: { 'X-CSRFToken': csrfToken() }, body: data, signal: state.controller.signal,
        });
        const result = await readResponse(response);
        if (version !== state.requestVersion) return;
        state.processed = decodeProcessed(result.image, result.mime);
        state.processedUrl = URL.createObjectURL(state.processed);
        showPreview(result.details, result.status);
    } catch (error) {
        if (version !== state.requestVersion) return;
        showPreview();
        showError(error.name === 'AbortError' ? 'AI took too long. Enter details manually.' : error.message);
    } finally {
        clearTimeout(timeout);
        if (version === state.requestVersion) state.controller = null;
    }
}

async function takePhoto() {
    if (!state.stream || camera.readyState < 2 || !camera.videoWidth) {
        el('native-camera').click();
        return;
    }
    const frame = el('camera-frame').getBoundingClientRect();
    const ratio = frame.width / frame.height;
    const width = camera.videoWidth;
    const height = camera.videoHeight;
    const cropWidth = Math.min(width, height * ratio);
    const cropHeight = Math.min(height, width / ratio);
    // Match the visible camera viewport, without drawing the guide into the photo.
    const canvas = document.createElement('canvas');
    const scale = Math.min(1, 1400 / Math.max(cropWidth, cropHeight));
    canvas.width = Math.max(1, Math.round(cropWidth * scale));
    canvas.height = Math.max(1, Math.round(cropHeight * scale));
    canvas.getContext('2d').drawImage(camera, (width - cropWidth) / 2, (height - cropHeight) / 2, cropWidth, cropHeight, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
        if (blob && state.screen === 'capture') processPhoto(new File([blob], 'capture.jpg', { type: 'image/jpeg' }), state.guide);
    }, 'image/jpeg', .93);
}

async function savePhoto(event) {
    event.preventDefault();
    if (state.saving || !state.original) return;
    state.saving = true;
    showError();
    el('save').disabled = true;
    el('save').textContent = 'Uploading…';
    const data = new FormData(form);
    const image = state.imageVersion === 'processed' ? state.processed : state.original;
    try {
        const compact = state.imageVersion === 'processed' ? image : await compactPhoto(image);
        const filename = compact.type === 'image/webp' ? 'clothing.webp' : compact.type === 'image/png' ? 'clothing.png' : 'clothing.jpg';
        data.append('image', compact, filename);
        await readResponse(await fetch(app.dataset.save, { method: 'POST', headers: { 'X-CSRFToken': csrfToken() }, body: data }));
        clearPhoto();
        if (window.WearlyUploadPlus?.next()) return; // wearly-plus-v1
        window.location.assign(app.dataset.wardrobe);
    } catch (error) {
        showError(error.message);
        state.saving = false;
        el('save').disabled = false;
        el('save').textContent = 'Upload';
    }
}

for (const button of document.querySelectorAll('[data-guide]')) button.addEventListener('click', () => setGuide(button.dataset.guide));
for (const id of ['mobile-gallery', 'desktop-gallery']) el(id).addEventListener('click', () => el('gallery').click());
for (const id of ['gallery', 'native-camera']) {
    el(id).addEventListener('change', (event) => {
        const file = event.target.files[0];
        event.target.value = '';
        if (file) processPhoto(file, id === 'native-camera' ? state.guide : '');
    });
}
el('start-camera').addEventListener('click', () => {
    if (navigator.mediaDevices?.getUserMedia) startCamera();
    else el('native-camera').click();
});
el('flip').addEventListener('click', () => {
    state.facing = state.facing === 'environment' ? 'user' : 'environment';
    startCamera();
});
el('shutter').addEventListener('click', takePhoto);
el('manual').addEventListener('click', () => { cancelProcessing(); showPreview(); });
el('replace').addEventListener('click', returnToCapture);
el('processed-tab').addEventListener('click', () => selectImage('processed'));
el('original-tab').addEventListener('click', () => selectImage('original'));
el('back').addEventListener('click', () => {
    if (state.saving) return;
    if (state.screen !== 'capture') returnToCapture();
    else window.location.assign(app.dataset.wardrobe);
});
el('name').addEventListener('input', () => { el('name').dataset.auto = 'false'; });
el('category').addEventListener('change', () => { setTypes(el('category').value); el('attributes').open = true; updateName(); });
for (const id of ['subcategory', 'primary_color']) el(id).addEventListener('change', updateName);
for (const id of ['secondary_color', 'style', 'occasion']) el(id).addEventListener('change', updateSummary);
form.addEventListener('invalid', (event) => {
    if (el('attributes').contains(event.target)) el('attributes').open = true;
}, true);
form.addEventListener('submit', savePhoto);
const drop = el('drop-zone');
for (const name of ['dragenter', 'dragover']) drop.addEventListener(name, (event) => { event.preventDefault(); drop.classList.add('dragging'); });
for (const name of ['dragleave', 'drop']) drop.addEventListener(name, (event) => { event.preventDefault(); drop.classList.remove('dragging'); });
drop.addEventListener('drop', (event) => {
    if (event.dataTransfer.files.length !== 1) showError('Choose one clothing photo at a time.');
    else processPhoto(event.dataTransfer.files[0]);
});
window.addEventListener('wearly:portrait', event => { if (event.detail.blocked) stopCamera(); else startCamera(); });
desktop.addEventListener('change', () => { if (desktop.matches) stopCamera(); else startCamera(); });
document.addEventListener('visibilitychange', () => { if (document.hidden) stopCamera(); else startCamera(); });
window.addEventListener('pagehide', () => { stopCamera(); cancelProcessing(); });
window.addEventListener('pageshow', (event) => { if (event.persisted && state.screen === 'capture') startCamera(); });
setGuide('body');
stopCamera();
startCamera();
