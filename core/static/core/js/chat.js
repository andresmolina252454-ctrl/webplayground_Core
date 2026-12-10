/* Chat directo (estilo Instagram): envío sin recargar y mensajes nuevos cada pocos segundos. */
(function () {
    'use strict';
    var box = document.getElementById('chatMessages');
    var form = document.getElementById('chatForm');
    if (!box || !form) return;

    var text = document.getElementById('chatText');
    var errorBox = document.getElementById('chatError');
    var sendBtn = document.getElementById('chatSend');
    var attach = document.getElementById('chatAttach');
    var pageInput = document.getElementById('chatPageId');
    var pollUrl = box.getAttribute('data-poll-url');
    var lastIncoming = parseInt(box.getAttribute('data-last-id'), 10) || 0;
    var lastDay = '';
    var days = box.querySelectorAll('.chat-day');
    if (days.length) lastDay = days[days.length - 1].textContent.trim();
    var sending = false;

    function scrollDown() { box.scrollTop = box.scrollHeight; }
    function nearBottom() { return box.scrollHeight - box.scrollTop - box.clientHeight < 140; }
    function showError(msg) {
        errorBox.textContent = msg || '';
        errorBox.style.display = msg ? 'block' : 'none';
    }

    function ticksNode(m) {
        var span = document.createElement('span');
        span.className = 'chat-ticks' + (m.read ? ' read' : '');
        span.setAttribute('data-tick', m.id);
        var i1 = document.createElement('i'); i1.className = 'fa fa-check';
        span.appendChild(i1);
        if (m.read) { var i2 = document.createElement('i'); i2.className = 'fa fa-check'; span.appendChild(i2); }
        return span;
    }

    function buildRow(m) {
        var row = document.createElement('div');
        row.className = 'chat-row ' + (m.mine ? 'mine' : 'theirs');
        row.setAttribute('data-id', m.id);
        var bubble = document.createElement('div');
        bubble.className = 'chat-bubble';

        if (m.page) {
            var card = document.createElement('a');
            card.className = 'chat-post-card';
            card.href = m.page.url;
            if (m.page.image) {
                var img = document.createElement('img');
                img.src = m.page.image; img.alt = '';
                card.appendChild(img);
            }
            var t = document.createElement('span');
            var ic = document.createElement('i'); ic.className = 'fa fa-file-text-o mr-1';
            t.appendChild(ic);
            t.appendChild(document.createTextNode(m.page.title.length > 60 ? m.page.title.slice(0, 57) + '...' : m.page.title));
            card.appendChild(t);
            bubble.appendChild(card);
        }
        if (m.text) {
            var tx = document.createElement('div');
            tx.className = 'chat-text';
            tx.textContent = m.text;   // textContent: nunca se interpreta HTML
            bubble.appendChild(tx);
        }
        var meta = document.createElement('div');
        meta.className = 'chat-meta';
        meta.appendChild(document.createTextNode(m.time + ' '));
        if (m.mine) meta.appendChild(ticksNode(m));
        bubble.appendChild(meta);
        row.appendChild(bubble);
        return row;
    }

    function append(m, forceScroll) {
        if (box.querySelector('[data-id="' + m.id + '"]')) return;
        var stick = forceScroll || nearBottom();
        var empty = document.getElementById('chatEmpty');
        if (empty) empty.parentNode.removeChild(empty);
        if (m.day && m.day !== lastDay) {
            var sep = document.createElement('div');
            sep.className = 'chat-day';
            sep.textContent = m.day;
            box.appendChild(sep);
            lastDay = m.day;
        }
        box.appendChild(buildRow(m));
        if (!m.mine && m.id > lastIncoming) lastIncoming = m.id;
        if (stick) scrollDown();
    }

    function markRead(ids) {
        (ids || []).forEach(function (id) {
            var t = box.querySelector('[data-tick="' + id + '"]');
            if (t && !t.classList.contains('read')) {
                t.classList.add('read');
                var i2 = document.createElement('i'); i2.className = 'fa fa-check';
                t.appendChild(i2);
            }
        });
    }

    function autosize() {
        text.style.height = 'auto';
        text.style.height = Math.min(text.scrollHeight, 120) + 'px';
    }

    function clearAttach() {
        pageInput.value = '';
        if (attach) attach.style.display = 'none';
    }

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        if (sending) return;
        var value = text.value.trim();
        if (!value && !pageInput.value) return;
        sending = true;
        sendBtn.disabled = true;
        showError('');
        fetch(form.action, {
            method: 'POST',
            body: new FormData(form),
            credentials: 'same-origin',
            headers: { 'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json' }
        }).then(function (r) {
            return r.json().then(function (d) { return { ok: r.ok, data: d }; }, function () { return { ok: false, data: {} }; });
        }).then(function (res) {
            if (res.ok && res.data.ok) {
                append(res.data.message, true);
                text.value = '';
                autosize();
                clearAttach();
            } else {
                showError(res.data.error || 'No se pudo enviar el mensaje.');
            }
        }).catch(function () {
            showError('Sin conexión. Inténtalo de nuevo.');
        }).then(function () {
            sending = false;
            sendBtn.disabled = false;
            text.focus();
        });
    });

    // Enter envía, Shift+Enter hace salto de línea
    text.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            form.dispatchEvent(new Event('submit', { cancelable: true }));
        }
    });
    text.addEventListener('input', autosize);

    var remove = document.getElementById('chatAttachRemove');
    if (remove) remove.addEventListener('click', clearAttach);

    function poll() {
        if (document.hidden) return;
        fetch(pollUrl + '?after=' + lastIncoming, {
            credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' }
        }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
            if (!d) return;
            (d.messages || []).forEach(function (m) { append(m, false); });
            markRead(d.read_ids);
        }).catch(function () {});
    }
    setInterval(poll, 3000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) poll(); });

    scrollDown();
    text.focus();
})();
