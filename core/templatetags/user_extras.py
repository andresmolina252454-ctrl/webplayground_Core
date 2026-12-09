from django import template
from django.templatetags.static import static

register = template.Library()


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
