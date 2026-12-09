from django.views.generic.base import TemplateView
from django.contrib.auth.models import User
from pages.models import Page


class HomePageView(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_pages'] = Page.objects.count()
        context['total_users'] = User.objects.count()
        context['recent_pages'] = Page.objects.select_related('author', 'author__profile').all()[:3]
        return context
