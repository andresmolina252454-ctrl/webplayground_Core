import os
import re
import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.dispatch import receiver
from django.db.models.signals import post_delete
from django.urls import reverse
from django.utils.text import slugify


def custom_page_image_upload(instance, filename):
    if instance.pk:
        try:
            old_instance = Page.objects.get(pk=instance.pk)
            if old_instance.image and old_instance.image.name != filename:
                old_instance.image.delete(save=False)
        except Page.DoesNotExist:
            pass
    ext = os.path.splitext(filename)[1].lower()
    return f'pages/images/{uuid.uuid4().hex[:12]}{ext}'


def custom_page_video_upload(instance, filename):
    if instance.pk:
        try:
            old_instance = Page.objects.get(pk=instance.pk)
            if old_instance.video and old_instance.video.name != filename:
                old_instance.video.delete(save=False)
        except Page.DoesNotExist:
            pass
    ext = os.path.splitext(filename)[1].lower()
    return f'pages/videos/{uuid.uuid4().hex[:12]}{ext}'


class Page(models.Model):
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='pages',
        null=True,
        blank=True,
        verbose_name="Autor"
    )
    title = models.CharField(verbose_name="Título", max_length=200)
    content = models.TextField(verbose_name="Contenido")
    image = models.ImageField(
        upload_to=custom_page_image_upload,
        null=True,
        blank=True,
        verbose_name="Fotografía"
    )
    video = models.FileField(
        upload_to=custom_page_video_upload,
        null=True,
        blank=True,
        verbose_name="Video",
        validators=[FileExtensionValidator(allowed_extensions=['mp4', 'webm', 'ogg', 'mov'])]
    )
    contact = models.CharField(
        verbose_name="Contacto (opcional)",
        max_length=150,
        null=True,
        blank=True,
        help_text="Teléfono, WhatsApp, correo electrónico o usuario de contacto."
    )
    link = models.URLField(
        verbose_name="Enlace (opcional)",
        max_length=250,
        null=True,
        blank=True,
        help_text="Enlace externo relacionado con la publicación (ej. https://...)."
    )
    order = models.SmallIntegerField(verbose_name="Orden", default=0)
    # --- Funciones sociales (v4) ---
    pinned = models.BooleanField(default=False, verbose_name="Anclada en el perfil")
    pinned_at = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de anclado")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Vistas")
    shares_count = models.PositiveIntegerField(default=0, verbose_name="Veces compartida")
    created = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    updated = models.DateTimeField(auto_now=True, verbose_name="Fecha de edición")

    class Meta:
        verbose_name = "página"
        verbose_name_plural = "páginas"
        ordering = ['order', '-created', 'title']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('pages:page', args=[self.pk, slugify(self.title) or 'publicacion'])

    @property
    def contact_info(self):
        """Devuelve datos listos para enlazar el contacto si es correo, teléfono/WhatsApp o URL."""
        if not self.contact:
            return None
        raw = self.contact.strip()
        if not raw:
            return None

        if re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', raw):
            return {
                'type': 'email',
                'label': raw,
                'url': f'mailto:{raw}',
            }

        if raw.startswith(('http://', 'https://')):
            return {
                'type': 'url',
                'label': raw,
                'url': raw,
            }

        digits = re.sub(r'\D', '', raw)
        if re.fullmatch(r'[\+\d\s\-\(\)]{7,22}', raw) and len(digits) >= 7:
            wa_digits = digits
            if len(digits) == 10 and digits.startswith('09'):
                wa_digits = '593' + digits[1:]
            tel_clean = '+' + digits if raw.startswith('+') else digits
            return {
                'type': 'phone',
                'label': raw,
                'tel_url': f'tel:{tel_clean}',
                'wa_url': f'https://wa.me/{wa_digits}',
            }

        return {
            'type': 'text',
            'label': raw,
            'url': None,
        }


class PageReaction(models.Model):
    """Calificación de una publicación: pulgar arriba (+1) o pulgar abajo (-1)."""
    LIKE = 1
    DISLIKE = -1
    VALUE_CHOICES = [(LIKE, "Me gusta"), (DISLIKE, "No me gusta")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='page_reactions')
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name='reactions')
    value = models.SmallIntegerField(choices=VALUE_CHOICES)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "calificación"
        verbose_name_plural = "calificaciones"
        constraints = [
            models.UniqueConstraint(fields=['user', 'page'], name='unique_reaction_per_user_page'),
        ]

    def __str__(self):
        return f"{self.user.username} -> {self.page_id} ({self.value})"


class SavedPage(models.Model):
    """Publicación guardada por un usuario (privado, solo lo ve quien guarda)."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_pages')
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name='saves')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "publicación guardada"
        verbose_name_plural = "publicaciones guardadas"
        constraints = [
            models.UniqueConstraint(fields=['user', 'page'], name='unique_save_per_user_page'),
        ]

    def __str__(self):
        return f"{self.user.username} guardó {self.page_id}"


class Comment(models.Model):
    """Comentario en una publicación. Admite una sola capa de respuestas."""
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='page_comments')
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies'
    )
    content = models.CharField(max_length=600, verbose_name="Comentario")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "comentario"
        verbose_name_plural = "comentarios"
        ordering = ['created']

    def __str__(self):
        return f"{self.author.username}: {self.content[:40]}"


@receiver(post_delete, sender=Page)
def cleanup_page_media(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)
    if instance.video:
        instance.video.delete(save=False)
