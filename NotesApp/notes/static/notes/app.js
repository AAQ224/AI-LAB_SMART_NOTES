const find = (selector, container = document) => container.querySelector(selector);
const menu = find('#menu');
const compact = matchMedia('(max-width: 820px)');
function setMenu(open) {
    menu.setAttribute('aria-expanded', open);
    root.classList.toggle('collapsed', !open);
    find('aside').inert = compact.matches && !open;
}
setMenu(!compact.matches);
compact.onchange = () => setMenu(!compact.matches);
menu.onclick = () => setMenu(root.classList.contains('collapsed'));
document.addEventListener('click', event => {
    if (compact.matches && !event.target.closest('aside,#menu')) setMenu(false);
});
const theme = find('#theme');
theme.value = root.dataset.theme;
theme.onchange = () => {
    root.dataset.theme = theme.value;
    preference('theme', theme.value);
};
find('#settings').onclick = () => find('dialog').showModal();
document.addEventListener('keydown', event => {
    if (find('dialog[open]')) return;
    if (event.key === 'Escape' && compact.matches) setMenu(false);
    if (event.target.matches('input, textarea, select')) return;
    if (event.key === '/') {
        event.preventDefault();
        find('[name=q]').focus();
    }
    if (event.altKey && event.key.toLowerCase() === 'n') {
        event.preventDefault();
        find('.new').click();
    }
});
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const layouts = document.querySelectorAll('button[data-layout]');
function showLayout(value) {
    root.dataset.layout = value;
    layouts.forEach(button => button.setAttribute('aria-pressed', button.dataset.layout === value));
}
showLayout(root.dataset.layout);
layouts.forEach(button => button.onclick = () => {
    const notes = [...document.querySelectorAll('.note')];
    const starts = notes.map(note => note.getBoundingClientRect());
    showLayout(button.dataset.layout);
    if (!reducedMotion.matches) {
        const ends = notes.map(note => note.getBoundingClientRect());
        notes.forEach((note,i) => {
            if (ends[i].top > innerHeight && starts[i].top > innerHeight) return;
            const dx = starts[i].left - ends[i].left;
            const dy = starts[i].top - ends[i].top;
            note.animate([{translate:dx+'px '+dy+'px',opacity:.45},{translate:'0 0',opacity:1}],
                {duration:260,easing:'ease-out'});
        });
    }
    preference('layout', root.dataset.layout);
});

const toast = find('#toast');
let timer;
function notify(message) {
    clearTimeout(timer);
    toast.textContent = message;
    timer = setTimeout(() => toast.textContent = '', 3500);
}
if (toast.textContent) notify(toast.textContent);

const deletion = find('#delete-dialog');
if (deletion) {
    document.querySelectorAll('[data-delete]').forEach(button => {
        button.onclick = () => {
            find('form', deletion).action = button.dataset.delete;
            find('p', deletion).textContent = button.dataset.title;
            deletion.showModal();
        };
    });
    find('[autofocus]', deletion).onclick = () => deletion.close();
    deletion.onclose = () => notify(deletion.dataset.cancelled);
}

function setupDeck(deck) {
    const cards = [...deck.querySelectorAll('details')];
    let position = 0;
    for (const card of cards) {
        find('summary',card).onclick = async event => {
            if (reducedMotion.matches) return;
            event.preventDefault();
            if (card.dataset.flipping) return;
            card.dataset.flipping = 'true';
            const sign = card.open ? -1 : 1;
            const pose = angle => ({transform:'perspective(900px) rotateY('+angle+'deg)'});
            await card.animate([pose(0),pose(90*sign)],{duration:155,easing:'ease-in'}).finished;
            if (!card.hidden) {
                card.open = !card.open;
                await card.animate([pose(-90*sign),pose(0)],{duration:190,easing:'ease-out'}).finished;
            }
            delete card.dataset.flipping;
        };
    }
    function move(step) {
        if (step === 0) {
            for (let i = cards.length - 1; i > 0; i--) {
                const j = Math.floor(Math.random() * (i + 1));
                [cards[i], cards[j]] = [cards[j], cards[i]];
            }
            position = 0;
        } else if (step) position += step;
        cards.forEach((card, i) => {
            card.open = false;
            card.hidden = i !== position;
        });
        if (step !== undefined && !reducedMotion.matches) {
            const offset = (root.dir === 'rtl' ? -1 : 1) * (step || 1) * 22;
            cards[position].animate([{opacity:0,translate:offset+'px 0'}, {opacity:1,translate:'0 0'}],
                {duration:230,easing:'ease-out'});
        }
        find('output', deck).value = (position + 1) + ' / ' + cards.length;
        find('progress', deck).value = position + 1;
        find('[data-step="-1"]', deck).disabled = position === 0;
        find('[data-step="1"]', deck).disabled = position === cards.length - 1;
    }
    deck.querySelectorAll('button[data-step]').forEach(button => {
        button.onclick = () => move(Number(button.dataset.step));
    });
    move();
}
document.querySelectorAll('.deck').forEach(setupDeck);
document.addEventListener('click', async event => {
    const toggle = event.target.closest('.run-info button');
    if (toggle) toggle.setAttribute('aria-expanded', toggle.getAttribute('aria-expanded') !== 'true');
    const button = event.target.closest('.copy');
    if (!button) return;
    try {
        await navigator.clipboard.writeText(find('.copyable', button.closest('article')).innerText);
        notify(toast.dataset.copied);
    } catch { notify(toast.dataset.failed); }
});

const busy = find('#busy');
const results = find('#results');
const historyBox = find('#history');
const composer = find('.ask');
if (composer) {
    const input = composer.elements.question;
    historyBox.scrollTop = historyBox.scrollHeight;
    function resizeComposer() {
        input.style.height = 'auto';
        input.style.height = Math.min(170, input.scrollHeight + 2) + 'px';
    }
    input.oninput = resizeComposer;
    resizeComposer();
    input.onkeydown = event => {
        if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
            event.preventDefault();
            composer.requestSubmit();
        }
    };
    historyBox.onclick = event => {
        const retry = event.target.closest('.retry');
        if (retry) {
            input.value = retry.closest('article').previousElementSibling.textContent;
            resizeComposer();
            composer.requestSubmit();
        }
    };
}
document.querySelectorAll('[data-ai]').forEach(form => {
    form.onsubmit = async event => {
        event.preventDefault();
        if (!busy.hidden) return;
        const data = new FormData(form);
        const controls = document.querySelectorAll('[data-ai] button, .retry, .ask textarea, [name=clear]');
        controls.forEach(control => control.disabled = true);
        const controller = new AbortController();
        find('#cancel').onclick = () => controller.abort();
        const start = performance.now();
        const clock = find('output', busy);
        clock.value = '0 s';
        const ticker = setInterval(() => clock.value = Math.floor((performance.now()-start)/1000)+' s', 500);
        busy.hidden = false;
        if (compact.matches || form === composer) busy.scrollIntoView({block:'nearest'});
        try {
            const response = await fetch(form.action, {method:'POST', body:data, signal:controller.signal});
            if (!response.ok) throw Error();
            const page = new DOMParser().parseFromString(await response.text(), 'text/html');
            const incoming = find('#results', page);
            if (response.redirected) {
                location.assign(response.url);
                return;
            }
            if (!incoming) throw Error();
            if (find('#tags', page)) find('#tags').replaceChildren(...find('#tags', page).children);
            if (find('.note_summarize', form)) {
                find('#saved-summary')?.remove();
                form.replaceChildren(...find('.note_summarize', page).form.children);
            } else {
                find('#saved-summary', incoming)?.remove();
            }
            incoming.querySelectorAll('.deck').forEach(setupDeck);
            document.querySelectorAll('#results [role=alert], #history [role=alert]').forEach(alert => alert.remove());
            if (incoming.children.length) {
                const target = form === composer ? historyBox : results;
                if (form === composer) target.append(...incoming.children);
                else target.prepend(...incoming.children);
                const item = form === composer ? target.lastElementChild : target.firstElementChild;
                item.scrollIntoView({block:'nearest'});
            } else if (form === composer) {
                historyBox.replaceChildren(...find('#history', page).children);
                historyBox.scrollTop = historyBox.scrollHeight;
                form.elements.question.value = '';
                form.elements.question.oninput();
                composer.scrollIntoView({block:'nearest'});
            }
        } catch (error) {
            if (error.name !== 'AbortError') notify(toast.dataset.failed);
        } finally {
            clearInterval(ticker);
            controls.forEach(control => control.disabled = false);
            busy.hidden = true;
            if (form === composer) {
                historyBox.scrollTop = historyBox.scrollHeight;
                form.elements.question.focus({preventScroll:true});
            }
        }
    };
});

const study = find('.study');
if (study) {
    const splitter = find('#splitter');
    const rtl = root.dir === 'rtl';
    function setWidth(percent) {
        const width = Math.max(30, Math.min(70, Math.round(percent)));
        study.style.setProperty('--note-size', width + '%');
        splitter.setAttribute('aria-valuenow', width);
    }
    splitter.onpointerdown = event => {
        if (event.button !== 0) return;
        splitter.setPointerCapture(event.pointerId);
        study.classList.add('dragging');
    };
    splitter.onpointermove = event => {
        if (!splitter.hasPointerCapture(event.pointerId)) return;
        const rect = study.getBoundingClientRect();
        const offset = rtl ? rect.right - event.clientX : event.clientX - rect.left;
        setWidth(100 * offset / rect.width);
    };
    splitter.onlostpointercapture = () => study.classList.remove('dragging');
    splitter.ondblclick = () => setWidth(50);
    splitter.onkeydown = event => {
        const step = rtl ? -5 : 5;
        const width = Number(splitter.getAttribute('aria-valuenow'));
        const sizes = {ArrowLeft:width-step, ArrowRight:width+step, Home:30, End:70, Enter:50};
        if (!Object.hasOwn(sizes, event.key)) return;
        event.preventDefault();
        setWidth(sizes[event.key]);
    };
    const buttons = study.querySelectorAll('.focus-pane');
    function focusPane(pane) {
        if (pane) study.dataset.focus = pane;
        else delete study.dataset.focus;
        buttons.forEach(button => button.setAttribute('aria-pressed', button.dataset.pane === pane));
        if (pane) study.scrollIntoView({block:'nearest'});
    }
    buttons.forEach(button => {
        button.onclick = () => focusPane(study.dataset.focus === button.dataset.pane ? null : button.dataset.pane);
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && study.dataset.focus && !find('dialog[open]')) focusPane(null);
    });
}

// Animate visible cards once. Server-rendered values remain the accessible totals.
if (!reducedMotion.matches) {
    const tiles = document.querySelectorAll('.bento > *, .note, .feature');
    tiles.forEach((tile,i) => {
        if (i >= 15) return;
        tile.animate([{opacity:0,translate:'0 10px'}, {opacity:1,translate:'0 0'}],
            {duration:330,delay:i*35,fill:'backwards',easing:'ease-out'});
    });
    document.querySelectorAll('[data-count]').forEach(counter => {
        const total = Number(counter.dataset.count);
        if (!(total > 0)) return;
        const original = counter.textContent;
        counter.setAttribute('aria-label',original);
        const start = performance.now();
        function tick(now) {
            const fraction = Math.min(1, Math.max(0,(now-start)/650));
            if (fraction === 1 || reducedMotion.matches) {
                counter.textContent = original;
                return;
            }
            counter.textContent = Math.floor(total * (1 - (1-fraction)**3));
            requestAnimationFrame(tick);
        }
        requestAnimationFrame(tick);
    });
}
const grid = find('.notes');
if (grid && matchMedia('(hover:hover) and (pointer:fine)').matches) {
    let frame;
    grid.addEventListener('pointermove', event => {
        if (reducedMotion.matches) return;
        const tile = event.target.closest('.note');
        if (!tile) return;
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => {
            const box = tile.getBoundingClientRect();
            tile.style.setProperty('--x', (event.clientX-box.left)+'px');
            tile.style.setProperty('--y', (event.clientY-box.top)+'px');
        });
    }, {passive:true});
}
