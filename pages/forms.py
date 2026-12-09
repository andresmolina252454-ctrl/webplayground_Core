import os
from django import forms
from .models import Page


class PageForm(forms.ModelForm):
    class Meta:
        model = Page
        fields = ['title', 'content', 'image', 'video', 'contact', 'link', 'order']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título de la página'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Contenido de la página...'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': 'image/*',
                'id': 'id_image'
            }),
            'video': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': 'video/mp4,video/webm,video/ogg,video/quicktime',
                'id': 'id_video'
            }),
            'contact': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: +593 99 123 4567, correo@ejemplo.com o @usuario'
            }),
            'link': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://ejemplo.com'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'size'):
            max_size = 15 * 1024 * 1024  # 15 MB
            if image.size > max_size:
                raise forms.ValidationError("La fotografía supera el límite máximo permitido de 15 MB.")
        return image

    def clean_video(self):
        video = self.cleaned_data.get('video')
        if video and hasattr(video, 'size'):
            max_size = 100 * 1024 * 1024  # 100 MB
            if video.size > max_size:
                raise forms.ValidationError("El video supera el límite máximo permitido de 100 MB.")
            ext = os.path.splitext(video.name)[1].lower()
            if ext not in ['.mp4', '.webm', '.ogg', '.mov']:
                raise forms.ValidationError("Formato de video no soportado. Usa MP4, WebM, OGG o MOV.")
        return video
