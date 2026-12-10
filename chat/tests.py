import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from pages.models import Page

from .models import Conversation, Message

AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


class ChatTests(TestCase):
    def setUp(self):
        self.ana = User.objects.create_user('ana', 'ana@test.com', 'pass12345')
        self.beto = User.objects.create_user('beto', 'beto@test.com', 'pass12345')
        self.page = Page.objects.create(author=self.ana, title='Post de ana', content='x')

    def login(self, name):
        self.client.logout()
        self.client.login(username=name, password='pass12345')

    def test_requires_login(self):
        self.assertEqual(self.client.get(reverse('chat:inbox')).status_code, 302)
        self.assertEqual(self.client.get(reverse('chat:thread', args=['ana'])).status_code, 302)

    def test_single_conversation_per_pair(self):
        a = Conversation.between(self.ana, self.beto)
        b = Conversation.between(self.beto, self.ana)
        self.assertEqual(a.pk, b.pk)

    def test_send_poll_and_read_receipts(self):
        self.login('beto')
        r = self.client.post(reverse('chat:send', args=['ana']), {'text': 'Hola Ana'}, **AJAX).json()
        self.assertTrue(r['ok'])
        mid = r['message']['id']
        self.assertTrue(r['message']['mine'])
        self.assertFalse(r['message']['read'])

        # Ana recibe por polling y queda marcado como leído
        self.login('ana')
        p = self.client.get(reverse('chat:poll', args=['beto']) + '?after=0').json()
        self.assertEqual([m['text'] for m in p['messages']], ['Hola Ana'])
        self.assertFalse(p['messages'][0]['mine'])

        # Beto ve su mensaje como leído
        self.login('beto')
        p = self.client.get(reverse('chat:poll', args=['ana']) + '?after=0').json()
        self.assertIn(mid, p['read_ids'])
        self.assertEqual(p['messages'], [])

    def test_inbox_unread_and_last_message(self):
        self.login('beto')
        self.client.post(reverse('chat:send', args=['ana']), {'text': 'Hola'}, **AJAX)
        self.client.post(reverse('chat:send', args=['ana']), {'text': 'Segundo'}, **AJAX)
        self.login('ana')
        home = self.client.get(reverse('home'))
        self.assertContains(home, 'Mensajes')
        inbox = self.client.get(reverse('chat:inbox'))
        row = inbox.context['rows'][0]
        self.assertEqual(row['unread'], 2)
        self.assertEqual(row['preview'], 'Segundo')
        # al abrir el chat se marcan como leídos
        self.client.get(reverse('chat:thread', args=['beto']))
        inbox = self.client.get(reverse('chat:inbox'))
        self.assertEqual(inbox.context['rows'][0]['unread'], 0)

    def test_cannot_chat_with_self_or_suspended(self):
        self.login('ana')
        self.assertEqual(self.client.get(reverse('chat:thread', args=['ana'])).status_code, 404)
        self.beto.is_active = False
        self.beto.save()
        self.assertEqual(self.client.get(reverse('chat:thread', args=['beto'])).status_code, 404)
        r = self.client.post(reverse('chat:send', args=['beto']), {'text': 'hola'}, **AJAX)
        self.assertEqual(r.status_code, 404)

    def test_empty_and_too_long_rejected(self):
        self.login('ana')
        url = reverse('chat:send', args=['beto'])
        self.assertEqual(self.client.post(url, {'text': '  '}, **AJAX).status_code, 400)
        self.assertEqual(self.client.post(url, {'text': 'x' * 1001}, **AJAX).status_code, 400)
        self.assertEqual(Message.objects.count(), 0)

    def test_message_html_is_escaped_in_thread(self):
        self.login('ana')
        self.client.post(reverse('chat:send', args=['beto']), {'text': '<b>hola</b>'}, **AJAX)
        r = self.client.get(reverse('chat:thread', args=['beto']))
        self.assertNotContains(r, '<b>hola</b>')
        self.assertContains(r, '&lt;b&gt;hola&lt;/b&gt;')

    def test_write_to_author_about_post(self):
        self.login('beto')
        r = self.client.get(reverse('chat:thread', args=['ana']) + f'?post={self.page.pk}')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['attach_page'], self.page)
        sent = self.client.post(reverse('chat:send', args=['ana']),
                                {'text': 'Me interesa', 'page_id': self.page.pk}, **AJAX).json()
        self.assertEqual(sent['message']['page']['id'], self.page.pk)

    def test_share_post_in_chat_and_targets(self):
        self.login('beto')
        r = self.client.post(reverse('chat:share_post', args=['ana']), {'page_id': self.page.pk}).json()
        self.assertTrue(r['ok'])
        self.page.refresh_from_db()
        self.assertEqual(self.page.shares_count, 1)
        targets = self.client.get(reverse('chat:share_targets')).json()['users']
        self.assertEqual([u['username'] for u in targets], ['ana'])
        found = self.client.get(reverse('chat:share_targets') + '?q=an').json()['users']
        self.assertEqual([u['username'] for u in found], ['ana'])
        bad = self.client.post(reverse('chat:share_post', args=['ana']), {'page_id': 99999})
        self.assertEqual(bad.status_code, 400)
