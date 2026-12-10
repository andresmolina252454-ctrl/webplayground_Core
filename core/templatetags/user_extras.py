from urllib.parse import quote
from django import template
from django.db.models import Q
from django.templatetags.static import static

register = template.Library()


@register.filter
def urlquote(value):
    """Codifica texto para URLs usando %20 en lugar de +."""
    return quote(str(value or ''), safe='')


@register.simple_tag
def user_avatar_url(user):
    """Devuelve de forma segura la URL del avatar del usuario o el placeholder por defecto."""
    if user:
        try:
            profile = getattr(user, 'profile', None)
            if profile and profile.avatar:
                return profile.avatar.url
        except Exception:
            pass
    return static('core/img/placeholder.png')


@register.simple_tag
def user_bio_text(user):
    """Devuelve de forma segura la biografía del usuario sin fallar si no existe perfil."""
    if user:
        try:
            profile = getattr(user, 'profile', None)
            if profile and profile.bio:
                return profile.bio
        except Exception:
            pass
    return ''


@register.simple_tag
def unread_messages(user):
    """Cantidad de mensajes sin leer del usuario (para el globo de la barra superior)."""
    if not user or not user.is_authenticated:
        return 0
    from chat.models import Message
    return (
        Message.objects.filter(read_at__isnull=True)
        .filter(Q(conversation__user1=user) | Q(conversation__user2=user))
        .exclude(sender=user)
        .count()
    )


@register.simple_tag(takes_context=True)
def share_url(context, page):
    """URL absoluta de una publicación lista para compartir (https en producción)."""
    request = context.get('request')
    if not request:
        return page.get_absolute_url()
    host = request.get_host()
    scheme = 'http' if host.startswith(('127.0.0.1', 'localhost')) else 'https'
    return f"{scheme}://{host}{page.get_absolute_url()}"
