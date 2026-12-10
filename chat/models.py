from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q

from pages.models import Page


class Conversation(models.Model):
    """
    Conversación privada entre dos usuarios.
    Siempre se guarda con user1.id < user2.id para que solo exista UNA por pareja.
    """
    user1 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations_as_1')
    user2 = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations_as_2')
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "conversación"
        verbose_name_plural = "conversaciones"
        ordering = ['-updated']
        constraints = [
            models.UniqueConstraint(fields=['user1', 'user2'], name='unique_conversation_pair'),
        ]

    def __str__(self):
        return f"{self.user1.username} ↔ {self.user2.username}"

    @classmethod
    def between(cls, a, b):
        """Obtiene (o crea) la conversación entre los usuarios a y b."""
        first, second = (a, b) if a.pk < b.pk else (b, a)
        conv, _ = cls.objects.get_or_create(user1=first, user2=second)
        return conv

    @classmethod
    def for_user(cls, user):
        return cls.objects.filter(Q(user1=user) | Q(user2=user))

    def other(self, user):
        return self.user2 if self.user1_id == user.pk else self.user1


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    text = models.TextField(max_length=1000, blank=True)
    # Publicación adjunta (cuando se comparte una publicación o se escribe "sobre" ella)
    page = models.ForeignKey(Page, on_delete=models.SET_NULL, null=True, blank=True, related_name='chat_messages')
    created = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "mensaje"
        verbose_name_plural = "mensajes"
        ordering = ['id']
        indexes = [models.Index(fields=['conversation', 'id'])]

    def __str__(self):
        return f"{self.sender.username}: {self.text[:40]}"
