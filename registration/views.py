from django import forms
from django.db import transaction
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.views.generic import CreateView
from django.views.generic.edit import UpdateView
from .forms import EmailAuthenticationForm, UserCreationFormWithEmail, ProfileForm, EmailForm
from .models import Profile


class CustomLoginView(LoginView):
    form_class = EmailAuthenticationForm
    template_name = 'registration/login.html'
    redirect_authenticated_user = True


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
