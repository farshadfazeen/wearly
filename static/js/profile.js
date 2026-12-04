'use strict';

// Dialog controls and live avatar customization.
document.addEventListener('DOMContentLoaded', () => {
    const avatarForm = document.querySelector('#avatar-form');
    if (!avatarForm) return;
    const avatar = document.querySelector('.editor-preview .character-art');
    const readColors = (id) => JSON.parse(document.getElementById(id).textContent);
    const palettes = {skin: readColors('skin-values'), hair_color: readColors('hair-values'), eyes: readColors('eye-values')};

    function updateAvatar() {
        const values = new FormData(avatarForm);
        for (const [field, variable] of [['skin', '--skin'], ['hair_color', '--hair'], ['eyes', '--eyes']]) {
            avatar.style.setProperty(variable, palettes[field][values.get(field)]);
        }
        for (const [field, property] of [['face', 'face'], ['hair_style', 'hair'], ['beard', 'beard'], ['glasses', 'glasses'], ['eye_shape', 'eyeShape'], ['mouth', 'mouth'], ['headphones', 'headphones']]) {
            avatar.dataset[property] = values.get(field);
        }
    }
    const groups = {face: ['skin', 'face', 'mouth', 'beard'], hair: ['hair_style', 'hair_color'], eyes: ['eye_shape', 'eyes'], extras: ['glasses', 'headphones']};
    const tabs = [...avatarForm.querySelectorAll('[data-avatar-tab]')];
    const fields = [...avatarForm.querySelectorAll('[data-avatar-field]')];
    function showGroup(group) {
        tabs.forEach(tab => tab.setAttribute('aria-pressed', String(tab.dataset.avatarTab === group)));
        fields.forEach(field => { field.hidden = !groups[group].includes(field.dataset.avatarField); });
    }
    tabs.forEach(tab => tab.addEventListener('click', () => showGroup(tab.dataset.avatarTab)));
    for (const [field, colors] of Object.entries(palettes)) {
        avatarForm.querySelectorAll(`input[name="${field}"]`).forEach(input => {
            const label = input.closest('label');
            label.classList.add('color-option');
            label.style.setProperty('--swatch', colors[input.value]);
        });
    }
    avatarForm.querySelector('[data-avatar-random]').addEventListener('click', () => {
        fields.forEach(field => {
            const options = [...field.querySelectorAll('input[type="radio"]')];
            options[Math.floor(Math.random() * options.length)].checked = true;
        });
        updateAvatar();
    });
    avatarForm.querySelector('.avatar-toolbar').hidden = false;
    showGroup('face');
    avatarForm.addEventListener('change', updateAvatar);
    document.querySelectorAll('[data-open]').forEach(button => button.addEventListener('click', () => {
        const dialog = document.getElementById(button.dataset.open);
        if (dialog.id === 'avatar-editor') {
            avatarForm.reset();
            showGroup('face');
            updateAvatar();
        }
        dialog.showModal();
    }));
    document.querySelectorAll('[data-close]').forEach(button => button.addEventListener('click', () => button.closest('dialog').close()));
    document.querySelectorAll('[data-manage-collection]').forEach(button => button.addEventListener('click', () => {
        const dialog = document.getElementById('collection-manage');
        dialog.querySelectorAll('input[name="collection"]').forEach(input => { input.value = button.dataset.manageCollection; });
        dialog.querySelector('input[name="name"]').value = button.dataset.collectionName;
        dialog.querySelectorAll('.form-error').forEach(node => { node.hidden = true; });
        dialog.showModal();
    }));
    document.querySelectorAll('form[data-confirm]:not([data-json-form])').forEach(form => form.addEventListener('submit', event => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    }));

    // Existing wardrobe actions return JSON, so preserve the current profile tab after each update.
    document.querySelectorAll('form[data-json-form]').forEach(form => form.addEventListener('submit', async event => {
        event.preventDefault();
        if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) return;
        const button = form.querySelector('button[type="submit"], button:not([type])');
        const error = form.querySelector('.form-error');
        if (error) error.hidden = true;
        const body = new FormData(form);
        if (button) button.disabled = true;
        try {
            const response = await fetch(form.action, {method: 'POST', body, credentials: 'same-origin', headers: {'Accept': 'application/json'}});
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Could not save your changes.');
            window.location.reload();
        } catch (exception) {
            const message = exception.message || 'Please try again.';
            if (error) { error.textContent = message; error.hidden = false; }
            else window.alert(message);
        } finally {
            if (button) button.disabled = false;
        }
    }));
});
