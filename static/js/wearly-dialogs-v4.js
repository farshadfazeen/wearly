'use strict';
(() => {
    document.querySelectorAll('[data-open]').forEach(button => button.addEventListener('click', () => {
        const dialog = document.getElementById(button.dataset.open);
        if (dialog && typeof dialog.showModal === 'function' && !dialog.open) dialog.showModal();
    }));
    document.querySelectorAll('[data-close]').forEach(button => button.addEventListener('click', () => button.closest('dialog')?.close()));
    document.querySelectorAll('[data-manage-collection]').forEach(button => button.addEventListener('click', () => {
        const dialog = document.getElementById('collection-manage');
        if (!dialog) return;
        dialog.querySelectorAll('input[name="collection"]').forEach(input => input.value = button.dataset.manageCollection);
        const name = dialog.querySelector('input[name="name"]'); if (name) name.value = button.dataset.collectionName;
        dialog.querySelectorAll('.form-error').forEach(node => node.hidden = true);
        if (!dialog.open) dialog.showModal();
    }));
    document.querySelectorAll('form[data-confirm]:not([data-json-form])').forEach(form => form.addEventListener('submit', event => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    }));
    document.querySelectorAll('form[data-json-form]').forEach(form => form.addEventListener('submit', async event => {
        event.preventDefault();
        if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) return;
        const button = form.querySelector('button[type="submit"], button:not([type])');
        const error = form.querySelector('.form-error');
        if (error) error.hidden = true;
        if (button) button.disabled = true;
        try {
            const response = await fetch(form.action, {method:'POST',body:new FormData(form),credentials:'same-origin',headers:{Accept:'application/json'},cache:'no-store'});
            if (response.redirected) throw new Error('Your session may have expired. Sign in again.');
            if (!(response.headers.get('content-type')||'').includes('application/json')) throw new Error(`Collection request failed (HTTP ${response.status}). Please check the server log.`);
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || `Collection request failed (HTTP ${response.status}).`);
            const url = new URL(location.href);url.searchParams.set('tab','collections');url.hash='';try{sessionStorage.setItem('wearly:profile-scroll','collections');}catch{}if(url.href===location.href)location.reload();else location.assign(url.href);
        } catch (exception) {
            if (error) {error.textContent = exception.message || 'Please try again.'; error.hidden=false;}
            else alert(exception.message || 'Please try again.');
        } finally { if (button) button.disabled=false; }
    }));
})();
