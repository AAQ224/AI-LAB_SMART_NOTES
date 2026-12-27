import re

from django.db.models import Case, Q, When
from django.db.models.functions import Substr

from ..models import Note


TOOL = {
    "name": "search_notes",
    "description": "Search note titles and bodies using space-separated keywords. Keep technical names intact.",
    "parameters": {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
}


QUESTION_WORDS = {
    "ما", "هي", "هو", "كيف", "هل", "ماذا", "لماذا", "متى", "أين", "في", "عن",
    "what", "is", "are", "the", "a", "an", "how", "does", "do", "of", "why", "when", "where",
}


def search_notes(query):
    terms = dict.fromkeys(re.findall(r"\w+", query.lower()))
    keywords = [term for term in terms if term not in QUESTION_WORDS]
    if not keywords:
        return []

    # Rank before limiting so newer single-term hits cannot hide a better match.
    matches = Q()
    score = 0
    for keyword in keywords:
        hit = Q(title__icontains=keyword) | Q(body__icontains=keyword)
        matches |= hit
        score += Case(When(hit, then=1), default=0)

    return list(
        Note.objects.filter(matches).alias(score=score)
        .order_by("-score", "-created_at", "-pk")
        .values("id", "title", excerpt=Substr("body", 1, 3000))[:5]
    )
