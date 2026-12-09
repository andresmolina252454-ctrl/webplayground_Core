import os
import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.dispatch import receiver
from django.db.models.signals import post_delete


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
    order = models.SmallIntegerField(verbose_name="Orden", default=0)
    created = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    updated = models.DateTimeField(auto_now=True, verbose_name="Fecha de edición")

    class Meta:
        verbose_name = "página"
        verbose_name_plural = "páginas"
        ordering = ['order', '-created', 'title']

    def __str__(self):
        return self.title


@receiver(post_delete, sender=Page)
def cleanup_page_media(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)
    if instance.video:
        instance.video.delete(save=False)
