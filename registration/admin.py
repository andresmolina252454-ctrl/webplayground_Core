from django.contrib import admin
from django.utils.html import format_html
from .models import Profile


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
                '<img src="{}" style="width:36px; height:36px; border-radius:50%; object-fit:cover; border:2px solid #dc2626;" />',
                obj.avatar.url
            )
        return "Sin foto"
    avatar_preview.short_description = 'Avatar'
