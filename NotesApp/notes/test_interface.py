from unittest.mock import patch

from django.test import TestCase

from .models import AIUsage, Note


class InterfaceTests(TestCase):
    def setUp(self):
        self.note = Note.objects.create(title="Insights", body="Meet Friday")

    def test_language_cookie_and_direction(self):
        self.client.post("/i18n/setlang/", {"language": "ar", "next": "/"})
        response = self.client.get("/")
        self.assertContains(response, 'lang="ar" dir="rtl"')
        self.assertContains(response, "كل الملاحظات")
        self.assertContains(response, "Meet Friday")
        self.client.post("/i18n/setlang/", {"language": "en", "next": "/"})
        self.assertContains(self.client.get("/"), 'lang="en" dir="ltr"')

    @patch("notes.views.answer_note")
    def test_translated_missing_answer(self, answer):
        answer.return_value = ((None, None), "Gemini")
        page = self.client.post(f"/{self.note.pk}/ask/", {"question": "أين؟"},
                                HTTP_ACCEPT_LANGUAGE="ar")
        self.assertContains(page, "هذه المعلومة غير موجودة")

    @patch("notes.views.answer_note")
    def test_escaped_evidence(self, answer):
        answer.return_value = (("Friday", "<b>Friday</b>"), "Gemini")
        page = self.client.post(f"/{self.note.pk}/ask/", {"question": "When?"})
        self.assertContains(page, "&lt;b&gt;Friday&lt;/b&gt;")

    def test_filtered_attempts(self):
        for provider, operation, success in [
            ("Gemini", "Summary", True), ("Gemini", "Summary", False),
            ("Ollama", "Summary", True), ("Gemini", "Tags", True),
        ]:
            AIUsage.objects.create(provider=provider, operation=operation, success=success,
                                   duration_ms=200, input_tokens=0)
        page = self.client.get("/usage/?provider=Gemini&operation=Summary&status=ok")
        self.assertEqual(page.context["total"], 1)
        self.assertEqual(page.context["rate"], 100)
        self.assertEqual(page.context["inputs"], 0)
        self.assertIsNone(page.context["outputs"])
        self.assertEqual(page.context["comparison"][0]["wins"], 1)

    def test_no_attempts(self):
        page = self.client.get("/usage/")
        self.assertIsNone(page.context["rate"])
        self.assertContains(page, "Unavailable")
