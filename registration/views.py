from smtplib import SMTPException
from django import forms
from django.db import transaction
from django.db.models import Q, Count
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
from django.views.generic import CreateView, ListView
from django.views.generic.edit import UpdateView
from .forms import (
    EmailAuthenticationForm,
    CustomPasswordResetForm,
    UserCreationFormWithEmail,
    ProfileForm,
    EmailForm,
)
from .models import Profile
from pages.models import Page


def terminate_user_sessions(user):
    """Cierra inmediatamente todas las sesiones activas de un usuario suspendido."""
    active_sessions = Session.objects.filter(expire_date__gte=timezone.now())
    for session in active_sessions:
        data = session.get_decoded()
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
        if self.request.POST.get('remove_avatar') == '1':
            profile = self.get_object()
            if profile.avatar:
                profile.avatar.delete(save=False)
                profile.avatar = None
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
