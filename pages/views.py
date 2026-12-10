from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.shortcuts import redirect, get_object_or_404
from django.db.models import Q, F, Prefetch
from django.http import JsonResponse, HttpResponseBadRequest
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.decorators.http import require_POST
from .models import Page, PageReaction, SavedPage, Comment
from .forms import PageForm
from .utils import annotate_post_stats, is_admin, is_ajax, safe_next, visible_pages

MAX_PINNED = 3  # máximo de publicaciones ancladas por perfil


class AuthorOrStaffRequiredMixin(LoginRequiredMixin):
    """
    Permite editar o eliminar una publicación únicamente a su autor
    o a un administrador (is_staff / is_superuser).
    """
    login_url = reverse_lazy('login')

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        obj = self.get_object()
        is_owner = (obj.author_id is not None and obj.author_id == request.user.id)
        is_admin = (request.user.is_staff or request.user.is_superuser)
        if not (is_owner or is_admin):
            return redirect(reverse_lazy('pages:pages') + '?denied=1')
        return super().dispatch(request, *args, **kwargs)


class PageListView(ListView):
    model = Page
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset().select_related('author', 'author__profile')
        # Ocultar publicaciones de usuarios suspendidos a usuarios normales
        if not (self.request.user.is_authenticated and (self.request.user.is_staff or self.request.user.is_superuser)):
            queryset = queryset.filter(Q(author__isnull=True) | Q(author__is_active=True))

        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) |
                Q(content__icontains=q) |
                Q(author__username__icontains=q) |
                Q(contact__icontains=q)
            )

        if self.request.GET.get('mine') == '1' and self.request.user.is_authenticated:
            queryset = queryset.filter(author=self.request.user)

        author_id = self.request.GET.get('author', '').strip()
        if author_id.isdigit():
            queryset = queryset.filter(author_id=int(author_id))

        sort = self.request.GET.get('sort', 'default')
        if sort == 'newest':
            queryset = queryset.order_by('-created')
        elif sort == 'oldest':
            queryset = queryset.order_by('created')
        else:
            queryset = queryset.order_by('order', '-created', 'title')

        return annotate_post_stats(queryset, self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '').strip()
        context['only_mine'] = (self.request.GET.get('mine') == '1')
        context['current_sort'] = self.request.GET.get('sort', 'default')
        author_id = self.request.GET.get('author', '').strip()
        context['filter_author'] = None
        if author_id.isdigit():
            context['filter_author'] = User.objects.filter(pk=int(author_id)).first()
        return context


class PageDetailView(DetailView):
    model = Page

    def get_queryset(self):
        qs = super().get_queryset().select_related('author', 'author__profile')
        if not is_admin(self.request.user):
            qs = qs.filter(Q(author__isnull=True) | Q(author__is_active=True))
        return annotate_post_stats(qs, self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Cuenta una vista por sesión (y no cuenta las vistas del propio autor)
        viewed = self.request.session.get('viewed_pages', [])
        if obj.pk not in viewed and obj.author_id != self.request.user.id:
            Page.objects.filter(pk=obj.pk).update(views_count=F('views_count') + 1)
            obj.views_count += 1
            viewed.append(obj.pk)
            self.request.session['viewed_pages'] = viewed[-200:]
        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        replies_qs = Comment.objects.select_related('author', 'author__profile')
        if not is_admin(self.request.user):
            replies_qs = replies_qs.filter(author__is_active=True)
        comments_qs = (
            self.object.comments.filter(parent__isnull=True)
            .select_related('author', 'author__profile')
            .prefetch_related(Prefetch('replies', queryset=replies_qs))
        )
        if not is_admin(self.request.user):
            comments_qs = comments_qs.filter(author__is_active=True)
        context['comments'] = comments_qs
        context['comments_error'] = self.request.GET.get('comment_error')
        return context


class PageCreate(LoginRequiredMixin, CreateView):
    model = Page
    form_class = PageForm
    login_url = reverse_lazy('login')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_staff and 'order' in form.fields:
            form.fields.pop('order')
        return form

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('pages:pages') + '?created=1'


class PageUpdate(AuthorOrStaffRequiredMixin, UpdateView):
    model = Page
    form_class = PageForm
    template_name_suffix = '_update_form'

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_staff and 'order' in form.fields:
            form.fields.pop('order')
        return form

    def form_valid(self, form):
        page = self.get_object()
        if self.request.POST.get('remove_image') == '1' and not self.request.FILES.get('image'):
            if page.image:
                page.image.delete(save=False)
                form.instance.image = None
        if self.request.POST.get('remove_video') == '1' and not self.request.FILES.get('video'):
            if page.video:
                page.video.delete(save=False)
                form.instance.video = None
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('pages:update', args=[self.object.id]) + '?ok=1'


class PageDelete(AuthorOrStaffRequiredMixin, DeleteView):
    model = Page

    def get_success_url(self):
        return reverse_lazy('pages:pages') + '?deleted=1'


# ==============================================================================
# FUNCIONES SOCIALES: reaccionar, guardar, anclar, compartir y comentar
# ==============================================================================
def _reaction_payload(page, state):
    likes = PageReaction.objects.filter(page=page, value=PageReaction.LIKE).count()
    dislikes = PageReaction.objects.filter(page=page, value=PageReaction.DISLIKE).count()
    return {'ok': True, 'reaction': state, 'likes': likes, 'dislikes': dislikes}


@login_required
@require_POST
def react_page(request, pk):
    """Pulgar arriba / pulgar abajo. Volver a pulsar el mismo botón quita la calificación."""
    page = get_object_or_404(visible_pages(request.user), pk=pk)
    value = {'up': PageReaction.LIKE, 'down': PageReaction.DISLIKE}.get(request.POST.get('value'))
    if value is None:
        return HttpResponseBadRequest('Valor inválido')

    existing = PageReaction.objects.filter(user=request.user, page=page).first()
    if existing and existing.value == value:
        existing.delete()
        state = 0
    elif existing:
        existing.value = value
        existing.save(update_fields=['value', 'updated'])
        state = value
    else:
        PageReaction.objects.create(user=request.user, page=page, value=value)
        state = value

    if is_ajax(request):
        return JsonResponse(_reaction_payload(page, state))
    return redirect(safe_next(request, page.get_absolute_url()))


@login_required
@require_POST
def save_page(request, pk):
    """Guarda o quita de guardados una publicación."""
    page = get_object_or_404(visible_pages(request.user), pk=pk)
    obj, created = SavedPage.objects.get_or_create(user=request.user, page=page)
    if not created:
        obj.delete()
    saved = created
    if is_ajax(request):
        return JsonResponse({'ok': True, 'saved': saved})
    return redirect(safe_next(request, page.get_absolute_url()))


@login_required
@require_POST
def pin_page(request, pk):
    """Ancla / desancla una publicación propia al inicio del perfil (máx. 3)."""
    page = get_object_or_404(Page, pk=pk)
    if page.author_id != request.user.id:
        if is_ajax(request):
            return JsonResponse({'ok': False, 'error': 'Solo puedes anclar tus propias publicaciones.'}, status=403)
        return redirect(reverse_lazy('pages:pages') + '?denied=1')

    if page.pinned:
        page.pinned = False
        page.pinned_at = None
    else:
        pinned_total = Page.objects.filter(author=request.user, pinned=True).count()
        if pinned_total >= MAX_PINNED:
            msg = f'Solo puedes anclar hasta {MAX_PINNED} publicaciones. Desancla una primero.'
            if is_ajax(request):
                return JsonResponse({'ok': False, 'error': msg}, status=400)
            default = reverse_lazy('public_profile', args=[request.user.username]) + '?pin_limit=1'
            return redirect(default)
        page.pinned = True
        page.pinned_at = timezone.now()
    page.save(update_fields=['pinned', 'pinned_at'])

    if is_ajax(request):
        return JsonResponse({'ok': True, 'pinned': page.pinned})
    return redirect(safe_next(request, reverse_lazy('public_profile', args=[request.user.username])))


@require_POST
def share_page(request, pk):
    """Suma 1 al contador de veces compartida (lo llama el botón Compartir)."""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False}, status=401)
    page = get_object_or_404(visible_pages(request.user), pk=pk)
    Page.objects.filter(pk=page.pk).update(shares_count=F('shares_count') + 1)
    page.refresh_from_db(fields=['shares_count'])
    return JsonResponse({'ok': True, 'shares': page.shares_count})


@login_required
@require_POST
def comment_page(request, pk):
    """Publica un comentario (o una respuesta a otro comentario)."""
    page = get_object_or_404(visible_pages(request.user), pk=pk)
    content = (request.POST.get('content') or '').strip()
    base = page.get_absolute_url()
    if not content:
        return redirect(f'{base}?comment_error=empty#comentarios')
    if len(content) > 600:
        return redirect(f'{base}?comment_error=long#comentarios')

    parent = None
    parent_id = request.POST.get('parent', '').strip()
    if parent_id.isdigit():
        parent = Comment.objects.filter(pk=int(parent_id), page=page).first()
        if parent and parent.parent_id:
            parent = parent.parent  # solo una capa de respuestas

    comment = Comment.objects.create(page=page, author=request.user, parent=parent, content=content)
    return redirect(f'{base}#comment-{comment.pk}')


@login_required
@require_POST
def delete_comment(request, pk):
    """Puede borrar: el autor del comentario, el autor de la publicación o un administrador."""
    comment = get_object_or_404(Comment.objects.select_related('page'), pk=pk)
    allowed = (
        comment.author_id == request.user.id
        or comment.page.author_id == request.user.id
        or is_admin(request.user)
    )
    base = comment.page.get_absolute_url()
    if not allowed:
        return redirect(reverse_lazy('pages:pages') + '?denied=1')
    comment.delete()
    return redirect(f'{base}#comentarios')
