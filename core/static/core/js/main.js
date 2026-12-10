document.addEventListener('DOMContentLoaded', function () {
    // Vista previa de imagen al seleccionar archivo
    const imageInputs = document.querySelectorAll('input[type="file"][accept*="image"]');
    imageInputs.forEach(function (input) {
        input.addEventListener('change', function (e) {
            const file = e.target.files && e.target.files[0];
            const previewImg = document.getElementById('preview-image');
            const previewContainer = document.getElementById('preview-image-container');
            if (file && previewImg) {
                const reader = new FileReader();
                reader.onload = function (ev) {
                    previewImg.src = ev.target.result;
                    if (previewContainer) {
                        previewContainer.style.display = 'block';
                    }
                };
                reader.readAsDataURL(file);
            } else if (previewContainer) {
                previewContainer.style.display = 'none';
            }
        });
    });

    // Vista previa de video al seleccionar archivo
    const videoInput = document.getElementById('id_video');
    if (videoInput) {
        videoInput.addEventListener('change', function (e) {
            const file = e.target.files && e.target.files[0];
            const previewVideo = document.getElementById('preview-video');
            const previewVideoContainer = document.getElementById('preview-video-container');
            if (file && previewVideo) {
                const url = URL.createObjectURL(file);
                previewVideo.src = url;
                if (previewVideoContainer) {
                    previewVideoContainer.style.display = 'block';
                }
            } else if (previewVideoContainer) {
                previewVideoContainer.style.display = 'none';
            }
        });
    }

    // Mostrar / ocultar contraseña
    document.querySelectorAll('.toggle-password-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const targetId = btn.getAttribute('data-target');
            const input = document.getElementById(targetId);
            const icon = btn.querySelector('i');
            if (!input) return;
            if (input.type === 'password') {
                input.type = 'text';
                if (icon) {
                    icon.classList.remove('fa-eye');
                    icon.classList.add('fa-eye-slash');
                }
            } else {
                input.type = 'password';
                if (icon) {
                    icon.classList.remove('fa-eye-slash');
                    icon.classList.add('fa-eye');
                }
            }
        });
    });

    // Botones rápidos para autorrellenar contacto o enlace desde el perfil
    document.querySelectorAll('.fill-contact-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const field = document.getElementById('id_contact');
            if (field) {
                field.value = btn.getAttribute('data-value') || '';
                field.focus();
            }
        });
    });

    document.querySelectorAll('.fill-link-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const field = document.getElementById('id_link');
            if (field) {
                field.value = btn.getAttribute('data-value') || '';
                field.focus();
            }
        });
    });

    // Botón copiar información de contacto al portapapeles
    document.querySelectorAll('.copy-contact-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const text = btn.getAttribute('data-copy');
            if (!text) return;
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(text).then(function () {
                    const original = btn.innerHTML;
                    btn.innerHTML = '<i class="fa fa-check text-success mr-1"></i>Copiado';
                    setTimeout(function () { btn.innerHTML = original; }, 1800);
                });
            }
        });
    });
});
