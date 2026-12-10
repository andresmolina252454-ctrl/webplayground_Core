/* Funciones sociales v4: reacciones, guardados, anclar, seguir, compartir y envío por mensaje. */
(function () {
    'use strict';

    function swapIcon(btn, on, onClass, offClass) {
        var icon = btn.querySelector('.fa');
        if (!icon) return;
        icon.classList.remove(on ? offClass : onClass);
        icon.classList.add(on ? onClass : offClass);
    }

    function csrfToken() {
        var input = document.querySelector('#shareModal input[name="csrfmiddlewaretoken"]') ||
                    document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (input && input.value) return input.value;
        var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : '';
    }

    // ------------------------------------------------------------------
    // Formularios AJAX (calificar, guardar, anclar, seguir)
    // ------------------------------------------------------------------
    function handleResponse(kind, form, data) {
        var bar = form.closest('.post-actions');
        if (kind === 'react' && data.ok) {
            var up = bar.querySelector('.pa-up');
            var down = bar.querySelector('.pa-down');
            up.classList.toggle('active', data.reaction === 1);
            down.classList.toggle('active', data.reaction === -1);
            swapIcon(up, data.reaction === 1, 'fa-thumbs-up', 'fa-thumbs-o-up');
            swapIcon(down, data.reaction === -1, 'fa-thumbs-down', 'fa-thumbs-o-down');
            up.querySelector('[data-role="likes"]').textContent = data.likes;
            down.querySelector('[data-role="dislikes"]').textContent = data.dislikes;
        } else if (kind === 'save' && data.ok) {
            var save = form.querySelector('.pa-save');
            save.classList.toggle('active', data.saved);
            swapIcon(save, data.saved, 'fa-bookmark', 'fa-bookmark-o');
            var label = save.querySelector('.pa-label');
            if (label) label.textContent = data.saved ? 'Guardada' : 'Guardar';
        } else if (kind === 'pin') {
            if (data.ok) {
                window.location.reload();   // el orden del perfil cambia, se recarga
            } else {
                window.alert(data.error || 'No se pudo anclar la publicación.');
            }
        } else if (kind === 'follow' && data.ok) {
            var fbtn = form.querySelector('.follow-btn');
            fbtn.classList.toggle('btn-primary', !data.following);
            fbtn.classList.toggle('btn-outline-secondary', data.following);
            fbtn.setAttribute('data-following', data.following ? '1' : '0');
            fbtn.innerHTML = data.following
                ? '<i class="fa fa-check mr-1"></i>Siguiendo'
                : '<i class="fa fa-user-plus mr-1"></i>Seguir';
            document.querySelectorAll('[data-role="followers-count"]').forEach(function (n) {
                n.textContent = data.followers;
            });
        }
    }

    document.addEventListener('submit', function (e) {
        var form = e.target.closest ? e.target.closest('form.js-ajax-form') : null;
        if (!form) return;
        e.preventDefault();
        var kind = form.getAttribute('data-kind');
        var btn = form.querySelector('button[type="submit"]');
        if (btn) btn.disabled = true;

        fetch(form.action, {
            method: 'POST',
            body: new FormData(form),
            headers: { 'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json' },
            credentials: 'same-origin'
        }).then(function (res) {
            if (res.redirected && res.url.indexOf('/login') !== -1) {
                window.location.href = res.url;
                return null;
            }
            return res.json().then(function (data) { return data; }, function () { return { ok: false }; });
        }).then(function (data) {
            if (data) handleResponse(kind, form, data);
        }).catch(function () {
            // Si algo falla, se envía el formulario de la forma tradicional
            form.classList.remove('js-ajax-form');
            form.submit();
        }).then(function () {
            if (btn) btn.disabled = false;
        });
    });

    // ------------------------------------------------------------------
    // Compartir
    // ------------------------------------------------------------------
    function countShare(menu) {
        if (menu.getAttribute('data-auth') !== '1' || menu.getAttribute('data-counted') === '1') return;
        menu.setAttribute('data-counted', '1');
        var fd = new FormData();
        fd.append('csrfmiddlewaretoken', csrfToken());
        fetch(menu.getAttribute('data-share-count-url'), {
            method: 'POST', body: fd, credentials: 'same-origin',
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
        }).then(function (r) { return r.json(); }).then(function (d) {
            var bar = menu.closest('.post-actions');
            var n = bar && bar.querySelector('[data-role="shares"]');
            if (n && d.ok) n.textContent = d.shares;
        }).catch(function () {});
    }

    function copyText(text) {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            return navigator.clipboard.writeText(text);
        }
        return new Promise(function (resolve, reject) {
            var ta = document.createElement('textarea');
            ta.value = text;
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand('copy') ? resolve() : reject(); } catch (err) { reject(err); }
            document.body.removeChild(ta);
        });
    }

    // Mostrar "Compartir con…" solo si el navegador lo soporta (móviles)
    if (navigator.share) {
        document.querySelectorAll('[data-share="native"]').forEach(function (b) { b.style.display = ''; });
    }

    document.addEventListener('click', function (e) {
        var item = e.target.closest ? e.target.closest('.share-menu [data-share]') : null;
        if (!item) return;
        var menu = item.closest('.share-menu');
        var kind = item.getAttribute('data-share');
        var url = menu.getAttribute('data-url');
        var title = menu.getAttribute('data-title');

        if (kind === 'copy') {
            e.preventDefault();
            copyText(url).then(function () {
                // El menú se cierra al hacer clic, así que se avisa en el propio botón
                var toggle = menu.parentNode.querySelector('[data-toggle="dropdown"] .pa-label');
                if (toggle) {
                    var original = toggle.textContent;
                    toggle.textContent = '¡Enlace copiado!';
                    setTimeout(function () { toggle.textContent = original; }, 1800);
                }
                countShare(menu);
            }, function () { window.prompt('Copia este enlace:', url); });
        } else if (kind === 'native') {
            e.preventDefault();
            navigator.share({ title: title, url: url }).then(function () { countShare(menu); }, function () {});
        } else if (kind !== 'dm') {
            countShare(menu);   // WhatsApp, Telegram, Facebook, X, correo
        }
    });

    // ------------------------------------------------------------------
    // Ventana "Enviar por mensaje"
    // ------------------------------------------------------------------
    var modal = document.getElementById('shareModal');
    if (modal && window.jQuery) {
        var results = document.getElementById('shareResults');
        var search = document.getElementById('shareSearch');
        var status = document.getElementById('shareStatus');
        var titleBox = document.getElementById('shareModalTitle');
        var currentPage = null;
        var timer = null;

        function renderUsers(users) {
            results.innerHTML = '';
            if (!users.length) {
                var empty = document.createElement('p');
                empty.className = 'text-muted small mb-0';
                empty.textContent = search.value.trim()
                    ? 'No se encontraron usuarios.'
                    : 'Busca a alguien por su nombre de usuario.';
                results.appendChild(empty);
                return;
            }
            users.forEach(function (u) {
                var row = document.createElement('div');
                row.className = 'share-user';
                var img = document.createElement('img');
                img.src = u.avatar;
                img.alt = u.username;
                var name = document.createElement('span');
                name.className = 'share-name';
                name.textContent = u.username;
                var btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'btn btn-primary btn-sm';
                btn.textContent = 'Enviar';
                btn.addEventListener('click', function () { sendTo(u.username, btn); });
                row.appendChild(img); row.appendChild(name); row.appendChild(btn);
                results.appendChild(row);
            });
        }

        function load(q) {
            fetch(results.getAttribute('data-targets-url') + '?q=' + encodeURIComponent(q), {
                credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' }
            }).then(function (r) { return r.json(); }).then(function (d) { renderUsers(d.users || []); })
              .catch(function () { results.textContent = 'No se pudo cargar la lista.'; });
        }

        function sendTo(username, btn) {
            if (!currentPage) return;
            btn.disabled = true;
            var fd = new FormData();
            fd.append('csrfmiddlewaretoken', csrfToken());
            fd.append('page_id', currentPage);
            fetch(results.getAttribute('data-send-url') + encodeURIComponent(username) + '/compartir/', {
                method: 'POST', body: fd, credentials: 'same-origin',
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            }).then(function (r) { return r.json(); }).then(function (d) {
                if (d.ok) {
                    btn.className = 'btn btn-outline-secondary btn-sm';
                    btn.innerHTML = '<i class="fa fa-check"></i> Enviado';
                    status.className = 'small mt-2 text-success';
                    status.textContent = 'Publicación enviada a ' + username + '.';
                    document.querySelectorAll('.post-actions[data-page="' + currentPage + '"] [data-role="shares"]').forEach(function (el) {
                        var current = parseInt(el.textContent, 10) || 0;
                        el.textContent = current + 1;
                    });
                } else {
                    btn.disabled = false;
                    status.className = 'small mt-2 text-danger';
                    status.textContent = d.error || 'No se pudo enviar.';
                }
            }).catch(function () {
                btn.disabled = false;
                status.className = 'small mt-2 text-danger';
                status.textContent = 'No se pudo enviar. Inténtalo de nuevo.';
            });
        }

        window.jQuery(modal).on('show.bs.modal', function (ev) {
            var trigger = window.jQuery(ev.relatedTarget);
            currentPage = trigger.attr('data-page-id');
            titleBox.textContent = trigger.attr('data-page-title') || '';
            search.value = '';
            status.textContent = '';
            load('');
        });

        search.addEventListener('input', function () {
            clearTimeout(timer);
            timer = setTimeout(function () { load(search.value.trim()); }, 250);
        });
    }
})();
