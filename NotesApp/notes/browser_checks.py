"""Opt-in real browser checks against an isolated Django test database."""
import json
import os
import subprocess
from unittest.mock import patch

from django.contrib.staticfiles.testing import StaticLiveServerTestCase

from .models import Note


class BrowserChecks(StaticLiveServerTestCase):
    def test_workspace(self):
        note = Note.objects.create(title="Django ORM", body="The workshop starts Friday.")
        note.tags.create(name="django")
        agenda = Note.objects.create(title="Workshop agenda", body="Review migrations and models. Bring a sample project.")
        agenda.tags.create(name="workshop")
        agenda.tags.add(*note.tags.all())
        Note.objects.create(title="أساسيات البرمجة", body="تطبيق عملي على قواعد البيانات")
        Note.objects.create(title="Research questions", body="How do we measure retrieval quality for multilingual notes?")
        Note.objects.create(title="Reading list", body="Read the chapter on data modeling before the next meeting.")
        Note.objects.create(title="واجهة المستخدم", body="مراجعة تباين الألوان ووضوح النصوص على الشاشات الصغيرة").tags.create(name="تصميم")
        with patch("notes.services.ai_service.requests.post") as post, patch.dict(
                os.environ, {"AI_PROVIDER": "ollama", "OLLAMA_MODEL": "qwen3:4b"}):
            def respond(*args, **kwargs):
                data = kwargs["json"]
                if "tools" in data:
                    return {"message": {"tool_calls": [{"function": {
                        "name": "search_notes", "arguments": {"query": "workshop"}}}]}}
                if data["format"].get("items", {}).get("type") == "string":
                    return {"response": json.dumps(["Workshop", "Starts", "Friday"])}
                if data["format"]["type"] == "array":
                    return {"response": json.dumps([
                        {"question": f"When does workshop {i} start?", "answer": "Friday"}
                        for i in range(1, 6)])}
                if "sources" in data["format"]["properties"]:
                    return {"response": json.dumps({"answer": "Friday", "sources": [note.pk]})}
                return {"response": json.dumps({"found": True, "answer": "Friday",
                                                 "evidence": note.body})}

            def reply(*args, **kwargs):
                from unittest.mock import Mock
                response = Mock()
                response.json.return_value = respond(*args, **kwargs)
                return response

            post.side_effect = reply
            subprocess.run(["node", "browser.mjs", self.live_server_url, str(note.pk)], check=True)
