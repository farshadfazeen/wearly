"use strict";

// Maintain the outfit canvas and filter the wardrobe without reloading.
const builder = document.querySelector('#look-builder');
if (builder) {
    const options = [...builder.querySelectorAll('.piece-option')];
    const canvas = document.querySelector('#canvas-pieces');
    const count = document.querySelector('#piece-count');
    const empty = document.querySelector('#canvas-empty');
    const search = document.querySelector('#item-search');
    let category = 'All';

    function updateCanvas() {
        const selected = options.filter(option => option.querySelector('input').checked);
        canvas.replaceChildren();
        selected.forEach(option => {
            const tile = document.createElement('div');
            tile.className = 'canvas-tile';
            tile.dataset.category = option.dataset.category;
            const image = document.createElement('img');
            image.src = option.dataset.image;
            image.alt = option.dataset.name;
            const remove = document.createElement('button');
            remove.type = 'button';
            remove.className = 'remove-piece';
            remove.textContent = '×';
            remove.setAttribute('aria-label', `Remove ${option.dataset.name}`);
            remove.addEventListener('click', () => {
                option.querySelector('input').checked = false;
                updateCanvas();
            });
            tile.append(image, remove);
            canvas.append(tile);
        });
        count.textContent = `${selected.length} ${selected.length === 1 ? 'piece' : 'pieces'}`;
        empty.hidden = selected.length > 0;
        canvas.hidden = selected.length === 0;
        builder.querySelectorAll('button[type="submit"]').forEach(button => {
            button.disabled = selected.length === 0 || selected.length > 12;
        });
    }

    function filterItems() {
        const query = search.value.trim().toLowerCase().split(/\s+/);
        let visible = 0;
        options.forEach(option => {
            const matches = (category === 'All' || category === option.dataset.category) &&
                query.every(word => option.dataset.search.toLowerCase().includes(word));
            option.hidden = !matches;
            visible += Number(matches);
        });
        document.querySelector('#no-pieces').hidden = visible !== 0;
    }

    options.forEach(option => option.querySelector('input').addEventListener('change', event => {
        if (options.filter(item => item.querySelector('input').checked).length > 12) {
            event.target.checked = false;
        }
        updateCanvas();
    }));
    builder.querySelectorAll('[data-category]').forEach(button => {
        if (button.tagName !== 'BUTTON') return;
        button.addEventListener('click', () => {
            category = button.dataset.category;
            builder.querySelectorAll('button[data-category]').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
            filterItems();
        });
    });
    search.addEventListener('input', filterItems);
    document.querySelector('#clear-look').addEventListener('click', () => {
        options.forEach(option => { option.querySelector('input').checked = false; });
        updateCanvas();
    });
    updateCanvas();
}

// Native dialogs preserve keyboard navigation and focus handling.
document.querySelectorAll('[data-dialog]').forEach(button => {
    button.addEventListener('click', () => document.getElementById(button.dataset.dialog).showModal());
});
document.querySelectorAll('[data-close]').forEach(button => {
    button.addEventListener('click', () => button.closest('dialog').close());
});
document.querySelectorAll('form[data-confirm]').forEach(form => {
    form.addEventListener('submit', event => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
});
const stylist = document.querySelector('#stylist-form');
if (stylist) {
    stylist.addEventListener('submit', () => {
        const button = stylist.querySelector('.generate-button');
        button.disabled = true;
        button.querySelector('span').textContent = 'Creating your looks…';
        document.querySelector('#stylist-loading').hidden = false;
        stylist.setAttribute('aria-busy', 'true');
    });
    window.addEventListener('pageshow', () => {
        stylist.querySelector('.generate-button').disabled = false;
        stylist.querySelector('.generate-button span').textContent = 'Generate my looks';
        document.querySelector('#stylist-loading').hidden = true;
        stylist.removeAttribute('aria-busy');
    });
}
