from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailAuthenticationBackend(ModelBackend):
    """
    Permite iniciar sesión utilizando el correo electrónico y la contraseña.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        email = kwargs.get('email') or username
        if not email or not password:
            return None
        email = email.strip().lower()
        try:
            user = User.objects.filter(email__iexact=email).first()
            if user and user.check_password(password) and self.user_can_authenticate(user):
                return user
        except Exception:
            return None
        return None
