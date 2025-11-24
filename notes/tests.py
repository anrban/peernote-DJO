from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Note, Collaborator

class PermissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user('owner', password='x')
        self.viewer = User.objects.create_user('viewer', password='x')
        self.editor = User.objects.create_user('editor', password='x')
        self.note = Note.objects.create(owner=self.owner, title='T', content='C')

    def test_owner_can_edit(self):
        self.client.login(username='owner', password='x')
        resp = self.client.get(reverse('notes:edit', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 200)

    def test_viewer_cannot_edit(self):
        Collaborator.objects.create(note=self.note, user=self.viewer, role='viewer')
        self.client.login(username='viewer', password='x')
        resp = self.client.get(reverse('notes:edit', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_editor_can_edit(self):
        Collaborator.objects.create(note=self.note, user=self.editor, role='editor')
        self.client.login(username='editor', password='x')
        resp = self.client.get(reverse('notes:edit', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 200)