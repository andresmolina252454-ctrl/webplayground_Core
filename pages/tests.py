from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Comment, Page, PageReaction, SavedPage

AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


class SocialBase(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user('ana', 'ana@test.com', 'pass12345')
        self.beto = User.objects.create_user('beto', 'beto@test.com', 'pass12345')
        self.page = Page.objects.create(author=self.ana, title='Hola mundo', content='Contenido de prueba')


class ReactionTests(SocialBase):
    def test_like_toggle_and_switch(self):
        self.client.login(username='beto', password='pass12345')
        url = reverse('pages:react', args=[self.page.pk])
        r = self.client.post(url, {'value': 'up'}, **AJAX).json()
        self.assertEqual((r['reaction'], r['likes'], r['dislikes']), (1, 1, 0))
        r = self.client.post(url, {'value': 'down'}, **AJAX).json()
        self.assertEqual((r['reaction'], r['likes'], r['dislikes']), (-1, 0, 1))
        r = self.client.post(url, {'value': 'down'}, **AJAX).json()
        self.assertEqual((r['reaction'], r['likes'], r['dislikes']), (0, 0, 0))
        self.assertEqual(PageReaction.objects.count(), 0)

    def test_requires_login_and_post(self):
        url = reverse('pages:react', args=[self.page.pk])
        self.assertEqual(self.client.post(url, {'value': 'up'}).status_code, 302)
        self.assertEqual(PageReaction.objects.count(), 0)
        self.client.login(username='beto', password='pass12345')
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {'value': 'zzz'}, **AJAX).status_code, 400)

    def test_cannot_react_to_suspended_author_page(self):
        self.ana.is_active = False
        self.ana.save()
        self.client.login(username='beto', password='pass12345')
        r = self.client.post(reverse('pages:react', args=[self.page.pk]), {'value': 'up'}, **AJAX)
        self.assertEqual(r.status_code, 404)


class SaveTests(SocialBase):
    def test_save_toggle(self):
        self.client.login(username='beto', password='pass12345')
        url = reverse('pages:save', args=[self.page.pk])
        self.assertTrue(self.client.post(url, **AJAX).json()['saved'])
        self.assertEqual(SavedPage.objects.count(), 1)
        self.assertFalse(self.client.post(url, **AJAX).json()['saved'])
        self.assertEqual(SavedPage.objects.count(), 0)


class PinTests(SocialBase):
    def test_only_author_can_pin(self):
        self.client.login(username='beto', password='pass12345')
        r = self.client.post(reverse('pages:pin', args=[self.page.pk]), **AJAX)
        self.assertEqual(r.status_code, 403)
        self.page.refresh_from_db()
        self.assertFalse(self.page.pinned)

    def test_pin_unpin_and_limit(self):
        self.client.login(username='ana', password='pass12345')
        pages = [Page.objects.create(author=self.ana, title=f'P{i}', content='x') for i in range(3)]
        for p in [self.page] + pages[:2]:
            self.assertTrue(self.client.post(reverse('pages:pin', args=[p.pk]), **AJAX).json()['pinned'])
        r = self.client.post(reverse('pages:pin', args=[pages[2].pk]), **AJAX)
        self.assertEqual(r.status_code, 400)
        # desanclar libera un espacio
        self.assertFalse(self.client.post(reverse('pages:pin', args=[self.page.pk]), **AJAX).json()['pinned'])
        self.assertTrue(self.client.post(reverse('pages:pin', args=[pages[2].pk]), **AJAX).json()['pinned'])

    def test_pinned_first_on_profile(self):
        newer = Page.objects.create(author=self.ana, title='Nueva', content='x')
        self.client.login(username='ana', password='pass12345')
        self.client.post(reverse('pages:pin', args=[self.page.pk]), **AJAX)
        r = self.client.get(reverse('public_profile', args=['ana']))
        ids = [p.pk for p in r.context['items']]
        self.assertEqual(ids, [self.page.pk, newer.pk])


class CommentTests(SocialBase):
    def test_comment_reply_and_delete_permissions(self):
        self.client.login(username='beto', password='pass12345')
        self.client.post(reverse('pages:comment', args=[self.page.pk]), {'content': 'Buen post'})
        c = Comment.objects.get()
        self.client.post(reverse('pages:comment', args=[self.page.pk]), {'content': 'Gracias', 'parent': c.pk})
        r2 = Comment.objects.get(parent=c)
        # respuesta a una respuesta se aplana a la capa 1
        self.client.post(reverse('pages:comment', args=[self.page.pk]), {'content': 'otra', 'parent': r2.pk})
        self.assertEqual(Comment.objects.filter(parent=c).count(), 2)

        detail = self.client.get(self.page.get_absolute_url())
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Buen post')
        self.assertContains(detail, 'Comentarios (3)')

        # un tercero no puede borrar
        User.objects.create_user('caro', 'caro@test.com', 'pass12345')
        self.client.login(username='caro', password='pass12345')
        self.client.post(reverse('pages:comment_delete', args=[c.pk]))
        self.assertTrue(Comment.objects.filter(pk=c.pk).exists())
        # el autor de la publicación sí puede
        self.client.login(username='ana', password='pass12345')
        self.client.post(reverse('pages:comment_delete', args=[c.pk]))
        self.assertFalse(Comment.objects.filter(pk=c.pk).exists())
        self.assertEqual(Comment.objects.count(), 0)  # las respuestas se borran en cascada

    def test_empty_and_long_comments_rejected(self):
        self.client.login(username='beto', password='pass12345')
        url = reverse('pages:comment', args=[self.page.pk])
        self.client.post(url, {'content': '   '})
        self.client.post(url, {'content': 'x' * 601})
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_html_is_escaped(self):
        self.client.login(username='beto', password='pass12345')
        self.client.post(reverse('pages:comment', args=[self.page.pk]), {'content': '<script>alert(1)</script>'})
        r = self.client.get(self.page.get_absolute_url())
        self.assertNotContains(r, '<script>alert(1)</script>')


class PageViewsTests(SocialBase):
    def test_view_counter_once_per_session_and_not_for_author(self):
        self.client.get(self.page.get_absolute_url())
        self.client.get(self.page.get_absolute_url())
        self.page.refresh_from_db()
        self.assertEqual(self.page.views_count, 1)
        self.client.login(username='ana', password='pass12345')
        self.client.get(self.page.get_absolute_url())
        self.page.refresh_from_db()
        self.assertEqual(self.page.views_count, 1)

    def test_list_and_detail_render_for_anonymous_and_user(self):
        for login in (False, True):
            if login:
                self.client.login(username='beto', password='pass12345')
            self.assertEqual(self.client.get(reverse('pages:pages')).status_code, 200)
            self.assertEqual(self.client.get(self.page.get_absolute_url()).status_code, 200)

    def test_share_counter(self):
        self.client.login(username='beto', password='pass12345')
        r = self.client.post(reverse('pages:share', args=[self.page.pk]), **AJAX).json()
        self.assertEqual(r['shares'], 1)

    def test_next_redirect_is_same_site_only(self):
        self.client.login(username='beto', password='pass12345')
        r = self.client.post(reverse('pages:save', args=[self.page.pk]), {'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', r['Location'])
