from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.utils.timesince import timesince
from .models import Profile, Follow
from .views import terminate_user_sessions


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Perfil y Avatar'
    fields = ('avatar', 'bio', 'link')


@admin.action(description="Suspender temporalmente las cuentas seleccionadas")
def suspend_users(modeladmin, request, queryset):
    qs = queryset.exclude(pk=request.user.pk)
    for u in qs:
        terminate_user_sessions(u)
    updated = qs.update(is_active=False)
    modeladmin.message_user(request, f"{updated} cuenta(s) suspendida(s) temporalmente.")


@admin.action(description="Reactivar las cuentas seleccionadas")
def activate_users(modeladmin, request, queryset):
    updated = queryset.update(is_active=True)
    modeladmin.message_user(request, f"{updated} cuenta(s) reactivada(s) correctamente.")


admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = (
        'avatar_preview',
        'username',
        'email',
        'is_active',
        'is_staff',
        'date_joined',
        'antiguedad',
        'last_login',
        'total_pages',
    )
    list_display_links = ('avatar_preview', 'username')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'date_joined', 'last_login')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'profile__bio')
    ordering = ('date_joined',)
    actions = [suspend_users, activate_users]

    def avatar_preview(self, obj):
        try:
            if hasattr(obj, 'profile') and obj.profile.avatar:
                return format_html(
                    '<img src="{}" style="width:34px; height:34px; border-radius:50%; object-fit:cover; border:2px solid #c81e32;" />',
                    obj.profile.avatar.url
                )
        except Exception:
            pass
        return format_html(
            '<span style="display:inline-block; width:34px; height:34px; line-height:34px; text-align:center; border-radius:50%; background:#f1f3f5; color:#6c757d; font-weight:bold;">{}</span>',
            obj.username[:1].upper()
        )
    avatar_preview.short_description = 'Foto'

    def antiguedad(self, obj):
        return f"Hace {timesince(obj.date_joined)}"
    antiguedad.short_description = 'Antigüedad'
    antiguedad.admin_order_field = 'date_joined'

    def total_pages(self, obj):
        return obj.pages.count()
    total_pages.short_description = 'Publicaciones'


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'get_email', 'avatar_preview', 'link')
    search_fields = ('user__username', 'user__email', 'bio')

    def get_email(self, obj):
        return obj.user.email
    get_email.short_description = 'Correo electrónico'

    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" style="width:36px; height:36px; border-radius:50%; object-fit:cover; border:2px solid #c81e32;" />',
                obj.avatar.url
            )
        return "Sin foto"
    avatar_preview.short_description = 'Avatar'


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ('follower', 'followed', 'created')
    search_fields = ('follower__username', 'followed__username')
