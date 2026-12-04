'use strict';

const token = document.querySelector('#wardrobe-token input')?.value || '';
const toast = document.getElementById('wardrobe-toast');
let toastTimer;
let busy = false;

function notify(message) {
    const dialog = document.querySelector('dialog[open]');
    if (dialog) {
        let status = dialog.querySelector('[data-dialog-status]');
        if (!status) {
            status = document.createElement('p');
            status.className = 'error';
            status.dataset.dialogStatus = '';
            status.setAttribute('role', 'alert');
            dialog.append(status);
        }
        status.textContent = message;
        return;
    }
    if (!toast) return;
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, 4000);
}

async function send(url, data) {
    if (busy) return;
    busy = true;
    try {
        const response = await fetch(url, {method: 'POST', credentials: 'same-origin', headers: {'X-CSRFToken': token, 'Accept': 'application/json'}, body: data});
        const result = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(result.error || 'Unable to save. Please try again.');
        return result;
    } finally {
        busy = false;
    }
}

function refresh(keepDialog = false) {
    try {
        sessionStorage.setItem('wearly-wardrobe-scroll', String(window.scrollY));
        if (keepDialog) sessionStorage.setItem('wearly-wardrobe-dialog', document.querySelector('dialog[open]')?.id || '');
    } catch (_) { /* Storage can be disabled in private browsers. */ }
    window.location.reload();
}

function restorePage() {
    try {
        const scroll = sessionStorage.getItem('wearly-wardrobe-scroll');
        const dialogId = sessionStorage.getItem('wearly-wardrobe-dialog');
        sessionStorage.removeItem('wearly-wardrobe-scroll');
        sessionStorage.removeItem('wearly-wardrobe-dialog');
        if (scroll !== null) requestAnimationFrame(() => window.scrollTo(0, Number(scroll)));
        if (dialogId) document.getElementById(dialogId)?.showModal();
    } catch (_) { /* Continue with default layout. */ }
}

function layout(value) {
    const grid = document.getElementById('wardrobe-grid');
    if (!grid) return;
    grid.classList.toggle('list-layout', value === 'list');
    document.querySelectorAll('[data-layout]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.layout === value)));
    try { localStorage.setItem('wearly-wardrobe-layout', value); } catch (_) { /* Layout still applies. */ }
}

async function itemAction(button) {
    if (busy) return;
    const {action, url, collection, date, redirect} = button.dataset;
    const enabled = button.dataset.enabled || String(button.getAttribute('aria-pressed') !== 'true');
    if (action === 'delete' && !window.confirm('Delete this clothing item and its wear history?')) return;
    const data = new FormData();
    data.set('action', action);
    data.set('enabled', enabled);
    if (collection) data.set('collection', collection);
    if (date) data.set('date', date);
    button.disabled = true;
    try {
        const result = await send(url, data);
        if (!result) return;
        if (redirect && result.deleted) window.location.assign(redirect);
        else refresh(action === 'collection');
    } catch (error) { notify(error.message); }
    finally { button.disabled = false; }
}

document.addEventListener('click', async event => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.dataset.open) document.getElementById(button.dataset.open)?.showModal();
    if (button.hasAttribute('data-close')) button.closest('dialog')?.close();
    if (button.dataset.layout) layout(button.dataset.layout);
    if (button.dataset.action) await itemAction(button);
    if (button.dataset.rename) {
        const form = document.getElementById('rename-form');
        form.hidden = false;
        form.elements.collection.value = button.dataset.rename;
        form.elements.name.value = button.dataset.name;
        form.elements.name.focus();
    }
    if (button.dataset.deleteCollection && !busy && window.confirm('Delete this collection? Your clothes will stay in your wardrobe.')) {
        const data = new FormData();
        data.set('action', 'delete');
        data.set('collection', button.dataset.deleteCollection);
        try { const result = await send(button.dataset.url, data); if (result) window.location.assign(window.location.pathname); }
        catch (error) { notify(error.message); }
    }
});

document.querySelectorAll('[data-json-form]').forEach(form => {
    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (busy || !form.reportValidity()) return;
        const submit = form.querySelector('button[type="submit"], button:not([type])');
        if (submit) submit.disabled = true;
        try { const result = await send(form.action, new FormData(form)); if (result) refresh(Boolean(form.closest('dialog')?.id.includes('collection'))); }
        catch (error) { notify(error.message); }
        finally { if (submit) submit.disabled = false; }
    });
});

const category = document.getElementById('filter-category');
const type = document.getElementById('filter-type');
function filterTypes() {
    if (!category || !type) return;
    for (const option of type.options) {
        option.hidden = Boolean(category.value && option.dataset.category && option.dataset.category !== category.value);
        option.disabled = option.hidden;
    }
    if (type.selectedOptions[0]?.disabled) type.value = '';
}
category?.addEventListener('change', filterTypes);
filterTypes();

const editCategory = document.getElementById('id_category');
const editType = document.getElementById('id_subcategory');
const catalogNode = document.getElementById('edit-catalog');
if (editCategory && editType && catalogNode) {
    const catalog = JSON.parse(catalogNode.textContent);
    function updateTypes() {
        const oldValue = editType.value;
        editType.replaceChildren(new Option('Choose type', ''));
        for (const name of catalog[editCategory.value] || []) editType.add(new Option(name, name));
        if ((catalog[editCategory.value] || []).includes(oldValue)) editType.value = oldValue;
    }
    editCategory.addEventListener('change', updateTypes);
    updateTypes();
}

try { layout(localStorage.getItem('wearly-wardrobe-layout') || 'grid'); } catch (_) { layout('grid'); }
restorePage();
if (new URLSearchParams(location.search).get('show_collections') === '1') {
    const collectionDialog = document.getElementById('collection-dialog');
    if (collectionDialog && !collectionDialog.open) collectionDialog.showModal();
    const cleanURL = new URL(location.href);
    cleanURL.searchParams.delete('show_collections');
    history.replaceState(history.state, '', cleanURL);
}
