import os
from unittest.mock import patch

from django.test import Client, TestCase
from django.urls import reverse

from .models import Note
from .services.ai_service import SummaryError, summarize_note


class SummaryTests(TestCase):
    def setUp(self):
        self.note = Note.objects.create(title="Plan", body="نقرأ ونكتب ونراجع.")
        self.url = reverse("note_summarize", args=[self.note.pk])
        self.detail = reverse("note_detail", args=[self.note.pk])
        self.enterContext(patch.dict(os.environ, GEMINI_API_KEY="", GEMINI_MODEL=""))
        self.env = {"GEMINI_API_KEY": "fake-key", "GEMINI_MODEL": "test-model"}
        for name in self.env:
            del os.environ[name]
        self.enterContext(patch("notes.services.ai_service.dotenv_values", return_value=self.env))
        self.sdk = self.enterContext(patch("notes.services.ai_service.genai.Client"))
        self.generate = self.sdk.return_value.__enter__.return_value.models.generate_content

    def test_detail_and_summary(self):
        browser = Client(enforce_csrf_checks=True)
        page = browser.get(self.detail)
        self.assertContains(page, "Summarize with AI")
        self.assertContains(page, self.url)
        self.sdk.assert_not_called()
        self.generate.return_value.text = '["نقرأ", "نكتب", "نراجع"]'
        response = browser.post(self.url, {
            "csrfmiddlewaretoken": browser.cookies["csrftoken"].value,
            "body": "ignored",
        })
        for point in ("نقرأ", "نكتب", "نراجع"):
            self.assertContains(response, f"<li>{point}</li>")
        self.assertContains(response, self.note.body)
        self.assertEqual(self.generate.call_args.kwargs["contents"], self.note.body)
        self.assertEqual(self.generate.call_args.kwargs["model"], "test-model")
        self.assertEqual(self.sdk.call_args.kwargs["api_key"], "fake-key")
        self.assertEqual(Note.objects.get(pk=self.note.pk).body, self.note.body)
        self.assertNotContains(browser.get(self.detail), "AI summary")

    def test_post_only(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.sdk.assert_not_called()

    def test_requires_csrf(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url).status_code, 403)
        self.sdk.assert_not_called()

    def test_missing_note(self):
        url = reverse("note_summarize", args=[self.note.pk + 1])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.sdk.assert_not_called()

    def test_error_hides_details(self):
        self.generate.side_effect = TimeoutError("private details fake-key")
        response = self.client.post(self.url)
        self.assertContains(response, "Could not summarize")
        self.assertNotContains(response, "private details")
        self.assertNotContains(response, "fake-key")

    def test_invalid_output(self):
        for output in (None, "invalid", '["one"]', '["one","two"," "]'):
            with self.subTest(output=output), self.assertRaises(SummaryError):
                self.generate.return_value.text = output
                summarize_note(self.note.body)

    def test_missing_configuration(self):
        self.env.clear()
        with self.assertRaises(SummaryError):
            summarize_note(self.note.body)
        self.sdk.assert_not_called()

    def test_empty_input(self):
        with self.assertRaises(SummaryError):
            summarize_note(" ")
        self.sdk.assert_not_called()
