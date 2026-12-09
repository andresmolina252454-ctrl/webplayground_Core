from django.contrib import admin
from .models import Page


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'has_image', 'has_video', 'order', 'created', 'updated')
    list_filter = ('created', 'author')
    list_editable = ('order',)
    search_fields = ('title', 'content', 'author__username', 'author__email')
    ordering = ('order', '-created', 'title')

    def has_image(self, obj):
        return bool(obj.image)
    has_image.boolean = True
    has_image.short_description = 'Foto'

    def has_video(self, obj):
        return bool(obj.video)
    has_video.boolean = True
    has_video.short_description = 'Video'
