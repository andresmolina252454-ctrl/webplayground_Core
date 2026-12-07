from django.contrib import admin
from django.urls import path, include
from pages.urls import pages_patterns

urlpatterns = [
    path('', include('core.urls')),
    path('pages/', include(pages_patterns)),
    path('admin/', admin.site.urls),
    # Paths de Auth de Django (login, logout, password_reset, etc.)
    path('accounts/', include('django.contrib.auth.urls')),
    # Paths personalizados de registro y perfil
    path('accounts/', include('registration.urls')),
]