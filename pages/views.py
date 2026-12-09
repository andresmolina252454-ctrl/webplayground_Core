from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.shortcuts import redirect, get_object_or_404
from django.db.models import Q
from django.contrib.auth.models import User
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Page
from .forms import PageForm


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

        return queryset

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
        if not (self.request.user.is_authenticated and (self.request.user.is_staff or self.request.user.is_superuser)):
            qs = qs.filter(Q(author__isnull=True) | Q(author__is_active=True))
        return qs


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
