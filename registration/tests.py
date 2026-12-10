from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from pages.models import Page, PageReaction, SavedPage

from .models import Follow

AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


class PublicProfileTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user('ana', 'ana@test.com', 'pass12345')
        self.beto = User.objects.create_user('beto', 'beto@test.com', 'pass12345')
        self.p1 = Page.objects.create(author=self.ana, title='Uno', content='x')
        self.p2 = Page.objects.create(author=self.beto, title='Dos', content='y')

    def test_anyone_can_view_a_profile(self):
        r = self.client.get(reverse('public_profile', args=['ana']))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Uno')
        self.assertNotContains(r, 'Dos')

    def test_suspended_profile_hidden_from_normal_users(self):
        self.beto.is_active = False
        self.beto.save()
        self.client.login(username='ana', password='pass12345')
        self.assertEqual(self.client.get(reverse('public_profile', args=['beto'])).status_code, 404)
        admin = User.objects.create_superuser('root', 'root@test.com', 'pass12345')
        self.client.login(username='root', password='pass12345')
        self.assertEqual(self.client.get(reverse('public_profile', args=['beto'])).status_code, 200)

    def test_private_tabs_only_for_owner(self):
        SavedPage.objects.create(user=self.ana, page=self.p2)
        PageReaction.objects.create(user=self.ana, page=self.p2, value=1)
        # otro usuario pidiendo ?tab=saved cae a "posts"
        self.client.login(username='beto', password='pass12345')
        r = self.client.get(reverse('public_profile', args=['ana']) + '?tab=saved')
        self.assertEqual(r.context['tab'], 'posts')
        # el dueño sí ve sus pestañas
        self.client.login(username='ana', password='pass12345')
        for tab, expected in (('saved', 'Dos'), ('liked', 'Dos')):
            r = self.client.get(reverse('public_profile', args=['ana']) + f'?tab={tab}')
            self.assertEqual(r.context['tab'], tab)
            self.assertContains(r, expected)
        r = self.client.get(reverse('public_profile', args=['ana']) + '?tab=disliked')
        self.assertEqual(r.context['tab'], 'disliked')
        self.assertEqual(len(r.context['items']), 0)

    def test_counts_are_not_distorted_by_tab_filters(self):
        # La publicación tiene 2 likes de distintas personas; en "Me gustaron" debe seguir mostrando 2
        carlos = User.objects.create_user('carlos', 'c@test.com', 'pass12345')
        PageReaction.objects.create(user=self.ana, page=self.p2, value=1)
        PageReaction.objects.create(user=carlos, page=self.p2, value=1)
        self.client.login(username='ana', password='pass12345')
        r = self.client.get(reverse('public_profile', args=['ana']) + '?tab=liked')
        self.assertEqual(r.context['items'][0].likes_count, 2)

    def test_follow_and_lists(self):
        self.client.login(username='ana', password='pass12345')
        url = reverse('follow', args=['beto'])
        r = self.client.post(url, **AJAX).json()
        self.assertTrue(r['following'])
        self.assertEqual(r['followers'], 1)
        r = self.client.get(reverse('public_profile', args=['beto']) + '?tab=followers')
        self.assertContains(r, 'ana')
        r = self.client.get(reverse('public_profile', args=['ana']) + '?tab=following')
        self.assertContains(r, 'beto')
        self.assertFalse(self.client.post(url, **AJAX).json()['following'])
        self.assertEqual(Follow.objects.count(), 0)

    def test_cannot_follow_self(self):
        self.client.login(username='ana', password='pass12345')
        r = self.client.post(reverse('follow', args=['ana']), **AJAX)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Follow.objects.count(), 0)

    def test_profile_stats(self):
        PageReaction.objects.create(user=self.beto, page=self.p1, value=1)
        r = self.client.get(reverse('public_profile', args=['ana']))
        self.assertEqual(r.context['stats']['likes'], 1)
        self.assertEqual(r.context['stats']['posts'], 1)

    def test_existing_pages_still_work(self):
        self.client.login(username='ana', password='pass12345')
        for name in ('profile', 'home'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
