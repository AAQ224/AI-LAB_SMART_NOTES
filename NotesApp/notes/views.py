from contextlib import contextmanager
from time import perf_counter
from secrets import token_hex

from django.http import HttpResponseBadRequest
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from .forms import NoteForm, QuestionForm
from .models import AIUsage, Note, Tag
from .services.ai_service import clear_note_cache, ask_notes, generate_flashcards, generate_tags, routing
from .services.ai_service import SummaryError, answer_note, summarize_note_with_provider


def about(request):
    return render(request, "notes/about.html")


def note_list(request):
    query = request.GET.get("q", "").strip()
    notes = Note.objects.order_by("-created_at")

    tag = request.GET.get("tag", "").strip().casefold()
    if tag:
        notes = notes.filter(tags__name=tag)
    if query:
        notes = notes.filter(
            Q(title__icontains=query) |
            Q(body__icontains=query)
        )

    return render(
        request,
        "notes/note_list.html",
        {
            "notes": notes.prefetch_related("tags"),
            "total": Note.objects.count(),
            "attempts": AIUsage.objects.count(),
            "query": query,
            "tag": tag,
            "tags": Tag.objects.filter(note__isnull=False).distinct().order_by("name"),
        }
    )


@require_POST
def preferences(request):
    mode = request.POST.get("mode")
    if mode not in ("auto", "gemini", "ollama"):
        return HttpResponseBadRequest()
    request.session["mode"] = mode
    target = request.POST.get("next", "/")
    return redirect(target if url_has_allowed_host_and_scheme(target, {request.get_host()}) else "/")


@contextmanager
def operation(request, context):
    session = request.session
    note = context.get("note")
    scope = [session.setdefault("ai_scope", token_hex(16)), note.pk if note else None,
             note.title if note else None]
    state = dict(mode=session.get("mode"), session=session, scope=scope, attempts=[])
    state["refresh"] = "regenerate" in request.POST
    token = routing.set(state)
    start = perf_counter()
    try:
        yield
    finally:
        routing.reset(token)
        context["elapsed"] = round((perf_counter() - start) * 1000)
        for key in ("cached", "fallback", "paused", "attempts"):
            context[key] = state.get(key)


def conversation(request, note=None):
    key = str(note.pk) if note else "collection"
    chats = request.session.get("chats", {})
    history = chats.get(key, [])
    context = {"history": history, "form": QuestionForm()}
    template = "notes/collection.html"
    if note:
        context["note"] = note
        template = "notes/note_detail.html"
    if request.method == "POST":
        if "clear" in request.POST:
            chats.pop(key, None)
            request.session["chats"] = chats
            return redirect("note_detail", pk=note.pk) if note else redirect("collection")
        form = context["form"] = QuestionForm(request.POST)
        if form.is_valid():
            question = form.cleaned_data["question"]
            previous = [{"question": item["question"], "answer": (item["answer"] or "")[:240]}
                        for item in history[-3:]]
            try:
                with operation(request, context):
                    if note:
                        created = timezone.localtime(note.created_at)
                        metadata = {
                            "title": note.title,
                            "created_at": created.isoformat(timespec="seconds"),
                            "creation_date": created.date().isoformat(),
                            "tags": list(note.tags.order_by("name").values_list("name", flat=True)),
                        }
                        result, context["provider"] = answer_note(
                            note.body, question, previous, metadata=metadata
                        )
                        context["answer"], context["evidence"] = result
                        context["missing"] = not context["answer"]
                    else:
                        result, context["provider"] = ask_notes(question, previous)
                        context["answer"], sources = result
                        context["sources"] = [{"id": row["id"], "title": row["title"]} for row in sources]
                turn = {k: v for k, v in context.items() if k not in ("form", "history", "note")}
                turn["question"] = question
                chats.pop(key, None)
                chats[key] = context["history"] = (history + [turn])[-12:]
                request.session["chats"] = dict(list(chats.items())[-6:])
            except SummaryError:
                context["error"] = (
                    _("Could not answer. We could not verify the answer against this note. Please try again.")
                    if note else _("Search failed. Check provider availability and tool support.")
                )
    return render(request, template, context)


@require_GET
def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk)
    return conversation(request, note)


@require_POST
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.POST.get("confirm") != "yes":
        messages.info(request, _("Deletion cancelled."))
        return redirect("note_detail", pk=pk)

    note.delete()
    clear_note_cache(pk)
    chats = request.session.get("chats", {})
    chats.pop(str(pk), None)
    if "collection" in chats:
        chats["collection"] = [
            turn for turn in chats["collection"]
            if not any(source["id"] == pk for source in turn.get("sources", []))
        ]
    request.session["chats"] = chats
    messages.success(request, _("Note deleted."))
    return redirect("note_list")


@require_POST
def note_summarize(request, pk):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm(),
               "history": request.session.get("chats", {}).get(str(note.pk), [])}
    try:
        with operation(request, context):
            points, provider = summarize_note_with_provider(note.body)
        updated = Note.objects.filter(pk=pk, body=note.body).update(
            summary=points, summary_hash=note.body_hash
        )
        if not updated:
            messages.warning(request, _("Note changed. Please try again."))
            return redirect("note_list")
        note.summary, note.summary_hash = points, note.body_hash
        context.update(summary=points, summary_provider=provider)
    except SummaryError as exc:
        context["error"] = _("Could not summarize this note.") + " " + _(exc.messages[exc.code])
    return render(request, "notes/note_detail.html", context)


def note_create(request):
    if request.method == "POST":
        form = NoteForm(request.POST)
        if form.is_valid():
            note = form.save()
            messages.success(request, _("Note saved."))
            return redirect("note_detail", pk=note.pk)
    else:
        form = NoteForm()
    return render(request, "notes/note_form.html", {"form": form})


def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.method == "POST":
        form = NoteForm(request.POST, instance=note)
        if form.is_valid():
            form.save()
            messages.success(request, _("Note saved."))
            return redirect("note_detail", pk=note.pk)
    else:
        form = NoteForm(instance=note)
    return render(request, "notes/note_form.html", {"form": form, "editing": True})


@require_POST
def note_ask(request, pk):
    note = get_object_or_404(Note, pk=pk)
    return conversation(request, note)


@require_POST
def note_tags(request, pk):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm(),
               "history": request.session.get("chats", {}).get(str(note.pk), [])}
    try:
        with operation(request, context):
            names, context["tag_provider"] = generate_tags(note.body)
        with transaction.atomic():
            note.tags.set([Tag.objects.get_or_create(name=name)[0] for name in names])
    except SummaryError:
        context["error"] = _("Could not generate tags. Existing tags are unchanged.")
    return render(request, "notes/note_detail.html", context)


def collection(request):
    return conversation(request)


def usage(request):
    rows = AIUsage.objects.order_by("-pk")
    filters = {}
    for field in ("provider", "operation"):
        filters[field + "s"] = AIUsage.objects.order_by(field).values_list(field, flat=True).distinct()
        if value := request.GET.get(field):
            rows = rows.filter(**{field: value})
    if request.GET.get("status") in ("ok", "failed"):
        rows = rows.filter(success=request.GET["status"] == "ok")
    stats = rows.aggregate(inputs=Sum("input_tokens"), outputs=Sum("output_tokens"),
                           total=Count("pk"), successful=Count("pk", filter=Q(success=True)),
                           average=Avg("duration_ms"))
    total = stats["total"]
    stats["failed"] = total - stats["successful"]
    stats["rate"] = 100 * stats["successful"] / total if total else None
    comparison = rows.order_by("provider").values("provider").annotate(
        attempts=Count("pk"), wins=Count("pk", filter=Q(success=True)), latency=Avg("duration_ms")
    )
    return render(request, "notes/usage.html", {
        "chart": list(reversed(list(rows.values("provider", "operation", "duration_ms", "success")[:40]))),
        "rows": rows[:100], "comparison": comparison, **filters, **stats,
    })


@require_POST
def flashcards(request, pk):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm(),
               "history": request.session.get("chats", {}).get(str(note.pk), [])}
    try:
        with operation(request, context):
            context["cards"], context["card_provider"] = generate_flashcards(note.body)
    except SummaryError:
        context["error"] = _("Could not generate five flashcards. Please try again.")
    return render(request, "notes/note_detail.html", context)
