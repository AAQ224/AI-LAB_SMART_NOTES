from django.test import Client, TestCase
from django.urls import reverse

from .models import Note


class NoteEditTests(TestCase):
    def setUp(self):
        self.note = Note.objects.create(title="Original", body="First draft")
        self.url = reverse("note_edit", args=[self.note.pk])
        self.detail = reverse("note_detail", args=[self.note.pk])
        self.data = {"title": "Revised", "body": "Second draft"}

    def test_edit_page_uses_shared_template(self):
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "notes/note_form.html")
        self.assertContains(response, "<h1>Edit note</h1>", html=True)

    def test_form_shows_existing_values(self):
        form = self.client.get(self.url).context["form"]
        self.assertEqual(form.instance, self.note)
        self.assertEqual(form["title"].value(), self.note.title)
        self.assertEqual(form["body"].value(), self.note.body)

    def test_update_redirects_to_detail(self):
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, self.detail)
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, self.data["title"])
        self.assertEqual(self.note.body, self.data["body"])

    def test_update_does_not_create_a_note(self):
        self.client.post(self.url, self.data)
        self.assertEqual(Note.objects.count(), 1)

    def test_invalid_input_preserves_original(self):
        for field, value in [("title", " "), ("title", "x" * 201), ("body", "")]:
            with self.subTest(field=field, length=len(value)):
                response = self.client.post(self.url, {**self.data, field: value})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertEqual(Note.objects.get().title, self.note.title)
                self.assertEqual(Note.objects.get().body, self.note.body)

    def test_missing_note_returns_404(self):
        url = reverse("note_edit", args=[self.note.pk + 1])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, self.data).status_code, 404)

    def test_detail_links_to_edit(self):
        response = self.client.get(self.detail)
        self.assertContains(response, f'<a href="{self.url}">Edit</a>', html=True)

    def test_update_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        page = client.get(self.url)
        self.assertContains(page, 'name="csrfmiddlewaretoken"')
        self.assertEqual(client.post(self.url, self.data).status_code, 403)
        token = page.context["csrf_token"]
        response = client.post(self.url, {**self.data, "csrfmiddlewaretoken": token})
        self.assertRedirects(response, self.detail)
