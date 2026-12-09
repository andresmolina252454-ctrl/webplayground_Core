from django.views.generic.base import TemplateView
from django.contrib.auth.models import User
from django.db.models import Q
from pages.models import Page


class HomePageView(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        active_pages = Page.objects.filter(Q(author__isnull=True) | Q(author__is_active=True))
        context['total_pages'] = active_pages.count()
        context['total_users'] = User.objects.filter(is_active=True).count()
        context['recent_pages'] = active_pages.select_related('author', 'author__profile').order_by('-created')[:3]
        return context
