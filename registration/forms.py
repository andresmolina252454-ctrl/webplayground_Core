import logging
from smtplib import SMTPException
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm, PasswordResetForm
from django.contrib.auth.models import User
from django.contrib.auth.validators import UnicodeUsernameValidator
from .models import Profile

logger = logging.getLogger(__name__)


class EmailAuthenticationForm(forms.Form):
    email = forms.EmailField(
        label="Correo electrónico",
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Correo electrónico',
            'autofocus': True,
            'autocomplete': 'email',
        })
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contraseña',
            'autocomplete': 'current-password',
        })
    )

    error_messages = {
        'invalid_login': "El correo electrónico o la contraseña son incorrectos. Verifica tus datos e inténtalo de nuevo.",
        'inactive': "Tu cuenta ha sido suspendida temporalmente por un administrador. Si crees que es un error, contacta al soporte.",
    }

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        email = self.cleaned_data.get('email')
        password = self.cleaned_data.get('password')

        if email and password:
            email_clean = email.strip().lower()
            # Verificamos primero si el usuario existe pero está suspendido
            existing_user = User.objects.filter(email__iexact=email_clean).first()
            if existing_user and existing_user.check_password(password) and not existing_user.is_active:
                raise forms.ValidationError(
                    self.error_messages['inactive'],
                    code='inactive',
                )

            self.user_cache = authenticate(self.request, username=email_clean, password=password)
            if self.user_cache is None:
                raise forms.ValidationError(
                    self.error_messages['invalid_login'],
                    code='invalid_login',
                )
            elif not self.user_cache.is_active:
                raise forms.ValidationError(
                    self.error_messages['inactive'],
                    code='inactive',
                )
        return self.cleaned_data

    def get_user(self):
        return self.user_cache


class CustomPasswordResetForm(PasswordResetForm):
    """
    Formulario mejorado de recuperación de contraseña:
    - Valida si el correo existe y si la cuenta está activa.
    - Envía correo en texto plano + HTML profesional.
    - Captura errores SMTP sin provocar error 500.
    """
    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            raise forms.ValidationError(
                "No existe ninguna cuenta registrada con ese correo electrónico. Verifica que esté bien escrito."
            )
        if not user.is_active:
            raise forms.ValidationError(
                "Esta cuenta se encuentra suspendida temporalmente y no puede restablecer su contraseña."
            )
        return email

    def send_mail(
        self,
        subject_template_name,
        email_template_name,
        context,
        from_email,
        to_email,
        html_email_template_name=None,
    ):
        context['site_name'] = 'Web Playground'
        try:
            super().send_mail(
                subject_template_name,
                email_template_name,
                context,
                from_email,
                to_email,
                html_email_template_name=html_email_template_name,
            )
        except (SMTPException, OSError) as exc:
            logger.exception("Error enviando correo de recuperación a %s: %s", to_email, exc)
            raise


class UserCreationFormWithEmail(UserCreationForm):
    email = forms.EmailField(
        required=True,
        label="Correo electrónico",
        help_text="Requerido. Será tu credencial para iniciar sesión.",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Correo electrónico'
        })
    )
    avatar = forms.ImageField(
        required=False,
        label="Foto de perfil (opcional)",
        widget=forms.FileInput(attrs={
            'class': 'form-control-file',
            'accept': 'image/*'
        })
    )

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].strip().lower()
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            avatar = self.cleaned_data.get("avatar")
            if avatar:
                profile.avatar = avatar
                profile.save()
        return user


class ProfileForm(forms.ModelForm):
    username = forms.CharField(
        required=True,
        max_length=150,
        label="Nombre de usuario",
        validators=[UnicodeUsernameValidator()],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nombre de usuario',
            'autocomplete': 'username',
        })
    )

    class Meta:
        model = Profile
        fields = ['avatar', 'bio', 'link']
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': 'image/*',
                'id': 'id_avatar'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Biografía'
            }),
            'link': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enlace web'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user_id:
            self.fields['username'].initial = self.instance.user.username

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()
        if not username:
            raise forms.ValidationError("El nombre de usuario no puede estar vacío.")
        qs = User.objects.filter(username__iexact=username)
        if self.instance and self.instance.user_id:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise forms.ValidationError("Este nombre de usuario ya está en uso por otra cuenta.")
        return username

    def save(self, commit=True):
        profile = super().save(commit=commit)
        new_username = self.cleaned_data.get("username")
        if new_username and profile.user_id and profile.user.username != new_username:
            profile.user.username = new_username
            if commit:
                profile.user.save(update_fields=['username'])
        return profile


class EmailForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        label="Nuevo correo electrónico",
        help_text="Requerido. Debe ser un correo válido y único.",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nuevo correo electrónico'
        })
    )

    class Meta:
        model = User
        fields = ['email']

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Este correo electrónico ya está en uso.")
        return email