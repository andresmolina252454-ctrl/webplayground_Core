from smtplib import SMTPException
from django import forms
from django.db import transaction
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum, OuterRef, Subquery
from django.http import Http404, JsonResponse
from django.urls import reverse_lazy
from django.shortcuts import redirect, get_object_or_404
from django.utils.decorators import method_decorator
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, PasswordResetView
from django.contrib.sessions.models import Session
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView
from django.views.generic.edit import UpdateView
from .forms import (
    EmailAuthenticationForm,
    CustomPasswordResetForm,
    UserCreationFormWithEmail,
    ProfileForm,
    EmailForm,
)
from .models import Profile, Follow
from pages.models import Page, PageReaction, SavedPage
from pages.utils import annotate_post_stats, is_admin, is_ajax, safe_next, visible_pages


def terminate_user_sessions(user):
    """Cierra inmediatamente todas las sesiones activas de un usuario suspendido."""
    active_sessions = Session.objects.filter(expire_date__gte=timezone.now())
    for session in active_sessions:
        try:
            data = session.get_decoded()
        except Exception:
            continue
        if str(data.get('_auth_user_id')) == str(user.id):
            session.delete()


class CustomLoginView(LoginView):
    form_class = EmailAuthenticationForm
    template_name = 'registration/login.html'
    redirect_authenticated_user = True


class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = 'registration/password_reset_form.html'
    email_template_name = 'registration/password_reset_email.html'
    html_email_template_name = 'registration/password_reset_email_html.html'
    subject_template_name = 'registration/password_reset_subject.txt'
    success_url = reverse_lazy('password_reset_done')

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except (SMTPException, OSError):
            form.add_error(
                None,
                "No se pudo conectar con el servidor de correo en este momento. Inténtalo de nuevo en unos minutos."
            )
            return self.form_invalid(form)


class SignUpView(CreateView):
    form_class = UserCreationFormWithEmail
    template_name = 'registration/signup.html'

    def get_success_url(self):
        return reverse_lazy('login') + '?register=1'

    @transaction.atomic
    def form_valid(self, form):
        return super().form_valid(form)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['username'].widget = forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej. andres_dev'
        })
        form.fields['email'].widget = forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tucorreo@ejemplo.com'
        })
        form.fields['password1'].widget = forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Mínimo 8 caracteres seguros'
        })
        form.fields['password2'].widget = forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repite tu contraseña'
        })
        return form


@method_decorator(login_required, name='dispatch')
class ProfileUpdate(UpdateView):
    form_class = ProfileForm
    template_name = 'registration/profile_form.html'

    def get_success_url(self):
        return reverse_lazy('profile') + '?updated=1'

    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

    def form_valid(self, form):
        if self.request.POST.get('remove_avatar') == '1' and not self.request.FILES.get('avatar'):
            profile = self.get_object()
            if profile.avatar:
                profile.avatar.delete(save=False)
                form.instance.avatar = None
        return super().form_valid(form)


@method_decorator(login_required, name='dispatch')
class EmailUpdate(UpdateView):
    form_class = EmailForm
    template_name = 'registration/profile_email_form.html'

    def get_success_url(self):
        return reverse_lazy('profile') + '?email_updated=1'

    def get_object(self):
        return self.request.user


# ==============================================================================
# PERFIL PÚBLICO (cualquier usuario puede inspeccionar el perfil de otro)
# ==============================================================================
PRIVATE_TABS = ('saved', 'liked', 'disliked')  # solo las ve el dueño del perfil
PUBLIC_TABS = ('posts', 'followers', 'following')


def get_visible_user(request, username):
    """Busca un usuario por nombre. Las cuentas suspendidas solo las ven los administradores."""
    target = get_object_or_404(User.objects.select_related('profile'), username=username)
    if not target.is_active and not is_admin(request.user) and target.pk != request.user.pk:
        raise Http404("Usuario no disponible")
    return target


class PublicProfileView(TemplateView):
    template_name = 'registration/public_profile.html'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        request = self.request
        target = get_visible_user(request, kwargs['username'])
        Profile.objects.get_or_create(user=target)
        is_owner = request.user.is_authenticated and request.user.pk == target.pk

        tab = request.GET.get('tab', 'posts')
        if tab not in PUBLIC_TABS + PRIVATE_TABS or (tab in PRIVATE_TABS and not is_owner):
            tab = 'posts'
        sort = request.GET.get('sort', 'default')

        # ---- Estadísticas del perfil
        user_pages = Page.objects.filter(author=target)
        stats = {
            'posts': user_pages.count(),
            'followers': Follow.objects.filter(followed=target, follower__is_active=True).count(),
            'following': Follow.objects.filter(follower=target, followed__is_active=True).count(),
            'likes': PageReaction.objects.filter(page__author=target, value=PageReaction.LIKE).count(),
            'views': user_pages.aggregate(total=Sum('views_count'))['total'] or 0,
        }

        # ---- Contenido de la pestaña activa
        items = None
        users_list = None
        base_pages = visible_pages(request.user)

        if tab == 'posts':
            qs = annotate_post_stats(base_pages.filter(author=target).select_related('author', 'author__profile'), request.user)
            if sort == 'popular':
                qs = qs.order_by('-pinned', '-likes_count', '-created')
            elif sort == 'oldest':
                qs = qs.order_by('-pinned', 'created')
            else:
                sort = 'default'
                qs = qs.order_by('-pinned', '-pinned_at', '-created')
            items = qs
        elif tab == 'saved':
            saved_at = SavedPage.objects.filter(page=OuterRef('pk'), user=target).values('created')[:1]
            qs = base_pages.filter(pk__in=SavedPage.objects.filter(user=target).values('page')).select_related('author', 'author__profile')
            items = annotate_post_stats(qs, request.user).annotate(saved_at=Subquery(saved_at)).order_by('-saved_at')
        elif tab in ('liked', 'disliked'):
            value = PageReaction.LIKE if tab == 'liked' else PageReaction.DISLIKE
            reacted = PageReaction.objects.filter(user=target, value=value)
            reacted_at = PageReaction.objects.filter(page=OuterRef('pk'), user=target).values('updated')[:1]
            qs = base_pages.filter(pk__in=reacted.values('page')).select_related('author', 'author__profile')
            items = annotate_post_stats(qs, request.user).annotate(reacted_at=Subquery(reacted_at)).order_by('-reacted_at')
        elif tab == 'followers':
            users_list = User.objects.filter(following_set__followed=target, is_active=True).select_related('profile').order_by('-following_set__created')
        elif tab == 'following':
            users_list = User.objects.filter(followers_set__follower=target, is_active=True).select_related('profile').order_by('-followers_set__created')

        source = items if items is not None else users_list
        paginator = Paginator(source, self.paginate_by)
        page_obj = paginator.get_page(request.GET.get('page'))

        # ---- ¿El usuario actual ya lo sigue?
        is_following = False
        if request.user.is_authenticated and not is_owner:
            is_following = Follow.objects.filter(follower=request.user, followed=target).exists()

        context.update({
            'profile_user': target,
            'is_owner': is_owner,
            'tab': tab,
            'sort': sort,
            'stats': stats,
            'page_obj': page_obj,
            'is_paginated': paginator.num_pages > 1,
            'items': page_obj if items is not None else None,
            'users_list': page_obj if users_list is not None else None,
            'is_following': is_following,
            'show_author': tab != 'posts',
            'show_pin': is_owner and tab == 'posts',
            'pin_limit': request.GET.get('pin_limit') == '1',
            'max_pinned': 3,
        })
        return context


@login_required
def toggle_follow(request, username):
    """Seguir / dejar de seguir a un usuario."""
    if request.method != 'POST':
        return redirect('public_profile', username=username)
    target = get_visible_user(request, username)
    if target.pk == request.user.pk:
        if is_ajax(request):
            return JsonResponse({'ok': False, 'error': 'No puedes seguirte a ti mismo.'}, status=400)
        return redirect('public_profile', username=username)

    obj, created = Follow.objects.get_or_create(follower=request.user, followed=target)
    if not created:
        obj.delete()
    following = created

    if is_ajax(request):
        followers = Follow.objects.filter(followed=target, follower__is_active=True).count()
        return JsonResponse({'ok': True, 'following': following, 'followers': followers})
    return redirect(safe_next(request, reverse_lazy('public_profile', args=[username])))


# ==============================================================================
# PANEL DE ADMINISTRACIÓN DE USUARIOS (SOLO STAFF / SUPERUSER)
# ==============================================================================
class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    login_url = reverse_lazy('login')

    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        return redirect(reverse_lazy('pages:pages') + '?denied=1')


class AdminUserListView(StaffRequiredMixin, ListView):
    model = User
    template_name = 'registration/admin_users.html'
    context_object_name = 'users_list'
    paginate_by = 15

    def get_queryset(self):
        qs = (
            User.objects.select_related('profile')
            .annotate(pages_count=Count('pages'))
        )

        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(username__icontains=q) |
                Q(email__icontains=q) |
                Q(first_name__icontains=q) |
                Q(last_name__icontains=q) |
                Q(profile__bio__icontains=q)
            )

        status = self.request.GET.get('status', 'all')
        if status == 'active':
            qs = qs.filter(is_active=True)
        elif status == 'suspended':
            qs = qs.filter(is_active=False)
        elif status == 'staff':
            qs = qs.filter(Q(is_staff=True) | Q(is_superuser=True))

        sort = self.request.GET.get('sort', 'oldest')
        if sort == 'newest':
            qs = qs.order_by('-date_joined')
        elif sort == 'oldest':
            qs = qs.order_by('date_joined')
        elif sort == 'last_login_desc':
            qs = qs.order_by('-last_login', '-date_joined')
        elif sort == 'last_login_asc':
            qs = qs.order_by('last_login', 'date_joined')
        elif sort == 'most_posts':
            qs = qs.order_by('-pages_count', 'date_joined')
        elif sort == 'username_asc':
            qs = qs.order_by('username')
        else:
            qs = qs.order_by('date_joined')

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '').strip()
        context['current_status'] = self.request.GET.get('status', 'all')
        context['current_sort'] = self.request.GET.get('sort', 'oldest')
        context['total_users_count'] = User.objects.count()
        context['active_users_count'] = User.objects.filter(is_active=True).count()
        context['suspended_users_count'] = User.objects.filter(is_active=False).count()
        context['total_pages_count'] = Page.objects.count()
        return context


class AdminToggleUserActiveView(StaffRequiredMixin, View):
    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.pk == request.user.pk:
            messages.error(request, "No puedes suspender tu propia cuenta de administrador.")
            return redirect('admin_users')
        if target.is_superuser and not request.user.is_superuser:
            messages.error(request, "No tienes permisos para suspender a un superusuario.")
            return redirect('admin_users')

        target.is_active = not target.is_active
        target.save(update_fields=['is_active'])

        if not target.is_active:
            terminate_user_sessions(target)
            messages.warning(
                request,
                f"La cuenta de '{target.username}' ha sido suspendida temporalmente y su sesión fue cerrada."
            )
        else:
            messages.success(
                request,
                f"La cuenta de '{target.username}' ha sido reactivada correctamente."
            )
        return redirect('admin_users')


class AdminToggleStaffView(StaffRequiredMixin, View):
    def post(self, request, pk):
        if not request.user.is_superuser:
            messages.error(request, "Solo un superusuario puede cambiar permisos de administrador.")
            return redirect('admin_users')

        target = get_object_or_404(User, pk=pk)
        if target.pk == request.user.pk:
            messages.error(request, "No puedes quitarte tus propios permisos de administrador.")
            return redirect('admin_users')

        target.is_staff = not target.is_staff
        target.save(update_fields=['is_staff'])
        if target.is_staff:
            messages.success(request, f"Se otorgaron permisos de administrador a '{target.username}'.")
        else:
            messages.info(request, f"Se retiraron los permisos de administrador a '{target.username}'.")
        return redirect('admin_users')


class AdminDeleteUserView(StaffRequiredMixin, View):
    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.pk == request.user.pk:
            messages.error(request, "No puedes eliminar tu propia cuenta de administrador.")
            return redirect('admin_users')
        if target.is_superuser and not request.user.is_superuser:
            messages.error(request, "No tienes permisos para eliminar a un superusuario.")
            return redirect('admin_users')

        username = target.username
        terminate_user_sessions(target)
        target.delete()
        messages.success(
            request,
            f"La cuenta '{username}', su perfil y todas sus publicaciones fueron eliminados permanentemente."
        )
        return redirect('admin_users')
