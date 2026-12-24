from django.test import TestCase
from django.urls import reverse

from .models import Note


class NoteTests(TestCase):
    def setUp(self):
        self.note = Note.objects.create(
            title="Python lists",
            body="A list keeps items in order."
        )

    def test_list_page_shows_the_note(self):
        response = self.client.get(reverse("note_list"))
        self.assertContains(response, "Python lists")

    def test_detail_page_shows_the_body(self):
        response = self.client.get(
            reverse("note_detail", args=[self.note.pk])
        )
        self.assertContains(response, "A list keeps items in order.")

    def test_can_create_a_note(self):
        self.client.post(
            reverse("note_create"),
            {
                "title": "Django",
                "body": "A web framework."
            }
        )
        self.assertTrue(
            Note.objects.filter(title="Django").exists()
        )

    def test_search_by_title(self):
        Note.objects.create(
            title="Django",
            body="A web framework."
        )

        response = self.client.get(
            reverse("note_list"),
            {"q": "Python"}
        )

        self.assertContains(response, "Python lists")
        self.assertNotContains(response, "Django")

    def test_search_by_body(self):
        response = self.client.get(
            reverse("note_list"),
            {"q": "keeps"}
        )

        self.assertContains(response, "Python lists")

    def test_search_is_case_insensitive(self):
        response = self.client.get(
            reverse("note_list"),
            {"q": "PYTHON"}
        )

        self.assertContains(response, "Python lists")

    def test_search_no_results(self):
        response = self.client.get(
            reverse("note_list"),
            {"q": "unknown"}
        )

        self.assertContains(response, "No notes found.")

    def test_empty_search_shows_all_notes(self):
        Note.objects.create(
            title="Django",
            body="A web framework."
        )

        response = self.client.get(
            reverse("note_list"),
            {"q": ""}
        )

        self.assertContains(response, "Python lists")
        self.assertContains(response, "Django")