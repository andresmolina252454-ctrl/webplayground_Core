"""Utilidades compartidas para las funciones sociales (reacciones, guardados, comentarios)."""
from django.db.models import (
    BooleanField, Count, Exists, IntegerField, OuterRef, Q, Subquery, Value,
)
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Page, PageReaction, SavedPage


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def visible_pages(user):
    """Publicaciones visibles: se ocultan las de usuarios suspendidos (salvo para administradores)."""
    qs = Page.objects.all()
    if not is_admin(user):
        qs = qs.filter(Q(author__isnull=True) | Q(author__is_active=True))
    return qs


def annotate_post_stats(qs, user):
    """
    Agrega a cada publicación: likes_count, dislikes_count, comments_total
    y, para el usuario actual, user_reaction (1 / -1 / None) y user_saved.
    """
    qs = qs.annotate(
        likes_count=Count('reactions', filter=Q(reactions__value=PageReaction.LIKE), distinct=True),
        dislikes_count=Count('reactions', filter=Q(reactions__value=PageReaction.DISLIKE), distinct=True),
        comments_total=Count('comments', distinct=True),
    )
    if user.is_authenticated:
        qs = qs.annotate(
            user_reaction=Subquery(
                PageReaction.objects.filter(page=OuterRef('pk'), user=user).values('value')[:1],
                output_field=IntegerField(),
            ),
            user_saved=Exists(SavedPage.objects.filter(page=OuterRef('pk'), user=user)),
        )
    else:
        qs = qs.annotate(
            user_reaction=Value(None, output_field=IntegerField()),
            user_saved=Value(False, output_field=BooleanField()),
        )
    return qs


def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def safe_next(request, default):
    """Devuelve la URL `next` solo si pertenece a este mismo sitio."""
    nxt = request.POST.get('next') or request.GET.get('next') or ''
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return nxt
    return default
