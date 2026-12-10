from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, F, OuterRef, Q, Subquery
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from pages.models import Page
from pages.utils import is_ajax, visible_pages
from registration.models import Follow

from .models import Conversation, Message

MAX_LEN = 1000
HISTORY = 100  # mensajes que se cargan al abrir un chat


def _chat_partner(request, username):
    """Usuario con quien se quiere hablar: activo y distinto de uno mismo."""
    partner = get_object_or_404(User.objects.select_related('profile'), username=username)
    if partner.pk == request.user.pk:
        raise Http404("No puedes chatear contigo mismo")
    if not partner.is_active:
        raise Http404("Usuario no disponible")
    return partner


def _avatar(user):
    try:
        if user.profile.avatar:
            return user.profile.avatar.url
    except Exception:
        pass
    return static('core/img/placeholder.png')


def serialize_message(msg, me):
    page = msg.page
    page_data = None
    if page is not None:
        page_data = {
            'id': page.pk,
            'title': page.title,
            'url': page.get_absolute_url(),
            'image': page.image.url if page.image else '',
        }
    return {
        'id': msg.pk,
        'mine': msg.sender_id == me.pk,
        'text': msg.text,
        'time': timezone.localtime(msg.created).strftime('%H:%M'),
        'day': timezone.localtime(msg.created).strftime('%d/%m/%Y'),
        'read': msg.read_at is not None,
        'page': page_data,
    }


def _mark_read(conv, me):
    conv.messages.filter(read_at__isnull=True).exclude(sender=me).update(read_at=timezone.now())


def _resolve_page(request, raw_id):
    """Publicación que se adjunta al mensaje (si el usuario la puede ver)."""
    if raw_id and str(raw_id).isdigit():
        return visible_pages(request.user).filter(pk=int(raw_id)).first()
    return None


@login_required
def inbox(request):
    """Bandeja de entrada: todas las conversaciones del usuario."""
    last = Message.objects.filter(conversation=OuterRef('pk')).order_by('-id')
    convs = (
        Conversation.for_user(request.user)
        .select_related('user1__profile', 'user2__profile')
        .annotate(
            unread=Count('messages', filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=request.user)),
            last_text=Subquery(last.values('text')[:1]),
            last_sender=Subquery(last.values('sender')[:1]),
            last_has_page=Subquery(last.values('page')[:1]),
            last_at=Subquery(last.values('created')[:1]),
        )
        .filter(last_at__isnull=False)
        .order_by('-last_at')
    )
    rows = []
    for c in convs:
        other = c.other(request.user)
        preview = c.last_text or ('Compartió una publicación' if c.last_has_page else '')
        rows.append({
            'conv': c, 'other': other, 'unread': c.unread, 'preview': preview,
            'mine': c.last_sender == request.user.pk, 'at': c.last_at,
        })
    return render(request, 'chat/inbox.html', {'rows': rows})


@login_required
def thread(request, username):
    """Chat con un usuario. Con ?post=ID se adjunta esa publicación al primer mensaje."""
    partner = _chat_partner(request, username)
    conv = Conversation.between(request.user, partner)
    _mark_read(conv, request.user)

    messages_qs = conv.messages.select_related('page', 'sender').order_by('-id')[:HISTORY]
    msgs = list(reversed(list(messages_qs)))
    attach = _resolve_page(request, request.GET.get('post'))
    return render(request, 'chat/thread.html', {
        'partner': partner,
        'conv': conv,
        'chat_messages': msgs,
        'last_incoming_id': max([m.pk for m in msgs if m.sender_id != request.user.pk], default=0),
        'attach_page': attach,
        'max_len': MAX_LEN,
    })


@login_required
@require_POST
def send(request, username):
    partner = _chat_partner(request, username)
    text = (request.POST.get('text') or '').strip()
    page = _resolve_page(request, request.POST.get('page_id'))

    error = None
    if not text and page is None:
        error = 'Escribe un mensaje.'
    elif len(text) > MAX_LEN:
        error = f'El mensaje no puede superar {MAX_LEN} caracteres.'

    if error:
        if is_ajax(request):
            return JsonResponse({'ok': False, 'error': error}, status=400)
        return redirect('chat:thread', username=username)

    conv = Conversation.between(request.user, partner)
    msg = Message.objects.create(conversation=conv, sender=request.user, text=text, page=page)
    conv.save(update_fields=['updated'])
    if is_ajax(request):
        return JsonResponse({'ok': True, 'message': serialize_message(msg, request.user)})
    return redirect('chat:thread', username=username)


@login_required
@require_GET
def poll(request, username):
    """Mensajes nuevos de la otra persona + cuáles de los míos ya fueron leídos."""
    partner = _chat_partner(request, username)
    conv = Conversation.between(request.user, partner)
    after = request.GET.get('after', '0')
    after = int(after) if after.isdigit() else 0

    new_msgs = list(conv.messages.filter(id__gt=after).exclude(sender=request.user).select_related('page'))
    _mark_read(conv, request.user)
    read_ids = list(
        conv.messages.filter(sender=request.user, read_at__isnull=False).order_by('-id').values_list('id', flat=True)[:50]
    )
    return JsonResponse({
        'messages': [serialize_message(m, request.user) for m in new_msgs],
        'read_ids': read_ids,
    })


@login_required
@require_GET
def share_targets(request):
    """Personas a las que se puede enviar una publicación (recientes, seguidos o búsqueda)."""
    q = (request.GET.get('q') or '').strip()
    me = request.user
    if q:
        users = User.objects.filter(is_active=True, username__icontains=q).exclude(pk=me.pk).select_related('profile')[:15]
    else:
        recent_ids = []
        for c in Conversation.for_user(me).order_by('-updated')[:15]:
            recent_ids.append(c.user2_id if c.user1_id == me.pk else c.user1_id)
        followed_ids = list(Follow.objects.filter(follower=me).values_list('followed_id', flat=True)[:15])
        ordered = list(dict.fromkeys(recent_ids + followed_ids))[:20]
        found = {u.pk: u for u in User.objects.filter(pk__in=ordered, is_active=True).select_related('profile')}
        users = [found[i] for i in ordered if i in found]
    return JsonResponse({'users': [{'username': u.username, 'avatar': _avatar(u)} for u in users]})


@login_required
@require_POST
def share_post(request, username):
    """Envía una publicación dentro del chat a otro usuario."""
    partner = _chat_partner(request, username)
    page = _resolve_page(request, request.POST.get('page_id'))
    if page is None:
        return JsonResponse({'ok': False, 'error': 'Publicación no disponible.'}, status=400)
    conv = Conversation.between(request.user, partner)
    Message.objects.create(conversation=conv, sender=request.user, text='', page=page)
    conv.save(update_fields=['updated'])
    Page.objects.filter(pk=page.pk).update(shares_count=F('shares_count') + 1)
    return JsonResponse({'ok': True, 'url': reverse('chat:thread', args=[partner.username])})
