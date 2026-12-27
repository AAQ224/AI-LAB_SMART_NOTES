from django import template
from django.utils.translation import get_language_bidi

register = template.Library()


@register.filter
def duration(ms):
    if ms is None:
        return ""
    if ms > 1000:
        seconds = f"{ms / 1000:.2f}".rstrip("0").rstrip(".")
        return seconds + (" ث" if get_language_bidi() else " s")
    return f"{ms} " + ("مللي ثانية" if get_language_bidi() else "ms")


@register.filter
def short_provider(label):
    provider, _, model = label.partition(" (")
    model = model.rstrip(")").removeprefix("models/")
    if provider == "Gemini":
        model = model.removeprefix("gemini-")
    return f"{provider} · {model}" if model else provider
