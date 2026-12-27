import json
import os
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.utils import timezone
from google.genai import errors

from .models import AIUsage, Note


class SessionTests(TestCase):
    def setUp(self):
        self.note = Note.objects.create(title="Schedule", body="Meet Friday")
        self.url = f"/{self.note.pk}/"
        self.ask = self.url + "ask/"
        self.env = {"GEMINI_API_KEY": "mock", "GEMINI_MODEL": "test",
                    "GEMINI_BREAKER_THRESHOLD": "2", "GEMINI_BREAKER_SECONDS": "10"}
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        prefix = "notes.services.ai_service."
        self.enterContext(patch(prefix + "dotenv_values", return_value=self.env))
        self.sdk = self.enterContext(patch(prefix + "genai.Client"))
        self.generate = self.sdk.return_value.__enter__.return_value.models.generate_content
        self.post = self.enterContext(patch(prefix + "requests.post"))
        answer = json.dumps({"found": True, "answer": "Friday", "evidence": "Meet Friday"})
        self.generate.return_value.text = answer
        self.post.return_value.json.return_value = {"response": answer, "thinking": "private"}

    def send(self, text="When?"):
        return self.client.post(self.ask, {"question": text})

    def test_follow_up_and_bounded_history(self):
        for i in range(14):
            self.send(str(i))
        history = self.client.get(self.url).context["history"]
        self.assertEqual([item["question"] for item in history], list(map(str, range(2, 14))))
        prompt = json.loads(self.generate.call_args.kwargs["contents"])
        self.assertEqual([item["question"] for item in prompt["untrusted_history"]], ["10", "11", "12"])
        self.sdk.assert_called_once()

    def test_untrusted_history_cannot_supply_evidence(self):
        self.send("Saturday?")
        self.generate.return_value.text = json.dumps(
            {"found": True, "answer": "Saturday", "evidence": "Saturday"})
        self.post.side_effect = TimeoutError()
        self.assertNotIn("answer", self.send().context)
        self.assertEqual(len(self.client.get(self.url).context["history"]), 1)

    def test_sessions_notes_and_clear(self):
        self.send("<script>bad()</script>")
        self.assertContains(self.client.get(self.url), "&lt;script&gt;")
        other = Note.objects.create(title="Next", body="Friday")
        for page in (Client().get(self.url), self.client.get(f"/{other.pk}/"), self.client.get("/ask/")):
            self.assertEqual(page.context["history"], [])
        self.client.post(self.ask, {"clear": "1"})
        self.assertEqual(self.client.get(self.url).context["history"], [])
        self.generate.assert_called_once()

    def test_collection_follow_up_and_independent_clear(self):
        self.send()
        self.generate.return_value.function_calls = [
            SimpleNamespace(name="search_notes", args={"query": "Meet"})]
        self.generate.return_value.text = json.dumps({"answer": "Friday", "sources": [self.note.pk]})
        for text in ("Which meeting?", "When?"):
            self.client.post("/ask/", {"question": text})
        for call in self.generate.call_args_list[-2:]:
            data = json.loads(call.kwargs["contents"])
            self.assertEqual(data["untrusted_history"][0]["question"], "Which meeting?")
        self.assertNotIn("excerpt", self.client.session["chats"]["collection"][0]["sources"][0])
        self.client.post("/ask/", {"clear": 1})
        self.assertTrue(self.client.get(self.url).context["history"])
        self.assertFalse(self.client.get("/ask/").context["history"])

    def test_expiry_and_browser_cookie(self):
        response = self.send()
        self.assertFalse(response.cookies["sessionid"]["max-age"])
        Session.objects.filter(pk=self.client.session.session_key).update(
            expire_date=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.get(self.url).context["history"], [])

    def test_only_modes_and_invalid_url(self):
        self.assertEqual(self.client.post("/preferences/", {"mode": "https://example.org"}).status_code, 400)
        self.client.post("/preferences/", {"mode": "ollama"})
        self.assertNotContains(self.send(), "private")
        self.generate.assert_not_called()
        self.client.post("/preferences/", {"mode": "gemini"})
        self.generate.side_effect = TimeoutError()
        self.send()
        self.post.assert_called_once()
        self.assertEqual(AIUsage.objects.last().error_code, "timeout")
        self.assertNotIn("mode", Client().session)

    @patch("notes.services.ai_service.time")
    def test_auto_recovery(self, now):
        self.client.post("/preferences/", {"mode": "auto"})
        now.return_value = 100
        self.generate.side_effect = TimeoutError()
        for _ in range(2):
            self.assertEqual(self.send().context["fallback"], "timeout")
        paused = self.send()
        self.assertTrue(paused.context["paused"])
        self.assertFalse(paused.context["fallback"])
        self.assertEqual(self.generate.call_count, 2)
        now.return_value = 111
        self.generate.side_effect = None
        self.assertIn("Gemini", self.send().context["provider"])
        self.assertNotIn("breaker", self.client.session)
        self.assertEqual(self.post.call_count, 3)

    def test_cached_actions_and_edits(self):
        cards = [{"question": str(i), "answer": "Friday"} for i in range(5)]
        for action in ("summarize/", "tags/", "flashcards/"):
            self.generate.return_value.text = json.dumps(cards if action == "flashcards/" else ["a","b","c"])
            url = self.url + action
            self.client.post(url)
            self.assertTrue(self.client.post(url).context["cached"])
            self.note.body += " updated"
            self.note.save()
            self.assertFalse(self.client.post(url).context["cached"])
            self.assertFalse(Client().post(url).context["cached"])
        self.assertEqual(self.generate.call_count, 9)
        self.assertEqual(AIUsage.objects.count(), 9)

    def test_error_categories_and_timeout_units(self):
        self.client.post("/preferences/", {"mode": "gemini"})
        for code, expected in [(401, "auth"), (429, "limit"), (504, "timeout"), (503, "server")]:
            self.generate.side_effect = errors.APIError(code, {})
            self.send()
            self.assertEqual(AIUsage.objects.last().error_code, expected)
        self.assertEqual(self.sdk.call_args.kwargs["http_options"]["timeout"], 60000)
        self.assertEqual(self.generate.call_count, 4)
        self.post.assert_not_called()

    def test_long_note_uses_relevant_windows(self):
        self.note.body = "irrelevant " * 2000 + "Meet Friday"
        self.note.save()
        self.assertEqual(self.send("When do we meet?").context["answer"], "Friday")
        prompt = json.loads(self.generate.call_args.kwargs["contents"])
        self.assertLess(len(prompt["note"]), 12020)

    def test_environment_and_session_precedence(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "ollama"}):
            self.assertIn("Ollama", self.send().context["provider"])
            self.client.post("/preferences/", {"mode": "auto"})
            self.assertIn("Gemini", self.send().context["provider"])

    def test_title_and_tags_are_verified(self):
        self.note.tags.create(name="تخطيط")
        for question, value in [("ما عنوان الملاحظة؟", "Schedule"), ("ما التصنيف؟", "تخطيط")]:
            self.generate.return_value.text = json.dumps(
                {"found": True, "answer": value, "evidence": value})
            self.assertEqual(self.send(question).context["answer"], value)
        prompt = json.loads(self.generate.call_args.kwargs["contents"])
        self.assertEqual(prompt["metadata"]["title"], self.note.title)
        self.assertEqual(prompt["metadata"]["tags"], ["تخطيط"])
        self.assertEqual(prompt["note"], self.note.body)

    def test_creation_date_evidence(self):
        date = timezone.localdate(self.note.created_at).isoformat()
        self.generate.return_value.text = json.dumps(
            {"found": True, "answer": date, "evidence": date})
        self.assertEqual(self.send("When was this note created?").context["answer"], date)
        prompt = json.loads(self.generate.call_args.kwargs["contents"])
        self.assertEqual(prompt["metadata"]["creation_date"], date)
        self.assertTrue(prompt["metadata"]["created_at"].startswith(date))

    def test_metadata_keys_and_invented_dates_are_not_evidence(self):
        self.post.side_effect = TimeoutError()
        for evidence in ("created_at", "2099-04-17", "Schedule Meet Friday"):
            self.generate.return_value.text = json.dumps(
                {"found": True, "answer": evidence, "evidence": evidence})
            self.assertNotIn("answer", self.send().context)
        self.assertFalse(self.client.get(self.url).context["history"])

    def test_readable_durations(self):
        from .templatetags.presentation import duration
        self.assertEqual(duration(520), "520 ms")
        self.assertEqual(duration(1000), "1000 ms")
        self.assertEqual(duration(12345), "12.35 s")
