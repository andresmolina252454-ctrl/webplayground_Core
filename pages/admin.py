from django.contrib import admin
from .models import Page


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'contact', 'has_link', 'has_image', 'has_video', 'order', 'created', 'updated')
    list_filter = ('created', 'author')
    list_editable = ('order',)
    search_fields = ('title', 'content', 'contact', 'link', 'author__username', 'author__email')
    ordering = ('order', '-created', 'title')

    def has_link(self, obj):
        return bool(obj.link)
    has_link.boolean = True
    has_link.short_description = 'Enlace'

    def has_image(self, obj):
        return bool(obj.image)
    has_image.boolean = True
    has_image.short_description = 'Foto'

    def has_video(self, obj):
        return bool(obj.video)
    has_video.boolean = True
    has_video.short_description = 'Video'
