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
});