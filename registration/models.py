from django.db import models
from django.contrib.auth.models import User
from django.dispatch import receiver
from django.db.models.signals import post_save


def custom_upload_to(instance, filename):
    if instance.pk:
        try:
            old_instance = Profile.objects.get(pk=instance.pk)
            if old_instance.avatar:
                old_instance.avatar.delete(save=False)
        except Profile.DoesNotExist:
            pass
    return f'profiles/{filename}'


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


@receiver(post_save, sender=User)
def ensure_profile_exists(sender, instance, **kwargs):
    if kwargs.get('created', False):
        Profile.objects.get_or_create(user=instance)
