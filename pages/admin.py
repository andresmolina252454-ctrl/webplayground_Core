from django.contrib import admin
from .models import Page


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'contact', 'has_link', 'has_image', 'has_video', 'pinned', 'views_count', 'order', 'created', 'updated')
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


from .models import PageReaction, SavedPage, Comment  # noqa: E402


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'page', 'short_content', 'parent', 'created')
    search_fields = ('content', 'author__username', 'page__title')
    list_filter = ('created',)

    def short_content(self, obj):
        return obj.content[:60]
    short_content.short_description = 'Comentario'


@admin.register(PageReaction)
class PageReactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'page', 'value', 'updated')
    list_filter = ('value',)
    search_fields = ('user__username', 'page__title')


@admin.register(SavedPage)
class SavedPageAdmin(admin.ModelAdmin):
    list_display = ('user', 'page', 'created')
    search_fields = ('user__username', 'page__title')
