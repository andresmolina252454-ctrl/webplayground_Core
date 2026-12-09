from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from pages.urls import pages_patterns
from registration.views import CustomLoginView

urlpatterns = [
    path('', include('core.urls')),
    path('pages/', include(pages_patterns)),
    path('admin/', admin.site.urls),
    # Vista personalizada de inicio de sesión con Correo y Contraseña
    path('accounts/login/', CustomLoginView.as_view(), name='login'),
    # Paths de Auth de Django (logout, password_reset, password_change, etc.)
    path('accounts/', include('django.contrib.auth.urls')),
    # Paths personalizados de registro y perfil
    path('accounts/', include('registration.urls')),
]

# Servir archivos multimedia (fotos de perfil) tanto en desarrollo como en producción local
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
    ]
