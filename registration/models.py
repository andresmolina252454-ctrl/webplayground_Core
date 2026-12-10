import os
import uuid
from django.db import models
from django.contrib.auth.models import User
from django.dispatch import receiver
from django.db.models.signals import post_save, post_delete


def custom_upload_to(instance, filename):
    if instance.pk:
        try:
            old_instance = Profile.objects.get(pk=instance.pk)
            if old_instance.avatar:
                old_instance.avatar.delete(save=False)
        except Profile.DoesNotExist:
            pass
    ext = os.path.splitext(filename)[1].lower() or '.png'
    uid = instance.user_id or uuid.uuid4().hex[:6]
    return f'profiles/avatar_{uid}_{uuid.uuid4().hex[:8]}{ext}'


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(
        upload_to=custom_upload_to,
        null=True,
        blank=True,
        verbose_name="Foto de perfil"
    )
    bio = models.TextField(null=True, blank=True, verbose_name="Biografía")
    link = models.URLField(max_length=200, null=True, blank=True, verbose_name="Enlace web")

    class Meta:
        verbose_name = "perfil"
        verbose_name_plural = "perfiles"
        ordering = ['user__username']

    def __str__(self):
        return f"Perfil de {self.user.username}"


class Follow(models.Model):
    """Relación de seguimiento: `follower` sigue a `followed`."""
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following_set')
    followed = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers_set')
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "seguimiento"
        verbose_name_plural = "seguimientos"
        constraints = [
            models.UniqueConstraint(fields=['follower', 'followed'], name='unique_follow_pair'),
        ]

    def __str__(self):
        return f"{self.follower.username} sigue a {self.followed.username}"


@receiver(post_save, sender=User)
def ensure_profile_exists(sender, instance, **kwargs):
    Profile.objects.get_or_create(user=instance)


@receiver(post_delete, sender=Profile)
def cleanup_profile_avatar(sender, instance, **kwargs):
    if instance.avatar:
        instance.avatar.delete(save=False)
