from django.db import transaction
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import NoteForm, QuestionForm
from .models import AIUsage, Note, Tag
from .services.ai_service import ask_notes, generate_flashcards, generate_tags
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
            "notes": notes,
            "query": query,
            "tag": tag,
            "tags": Tag.objects.filter(note__isnull=False).distinct().order_by("name"),
        }
    )


def note_detail(request, pk):
    note = get_object_or_404(Note, pk=pk)
    return render(request, "notes/note_detail.html", {"note": note, "form": QuestionForm()})


@require_POST
def note_summarize(request, pk):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm()}
    try:
        context["summary"], context["summary_provider"] = summarize_note_with_provider(note.body)
    except SummaryError as exc:
        context["summary_error"] = exc.public_message
    return render(request, "notes/note_detail.html", context)


def note_create(request):
    if request.method == "POST":
        form = NoteForm(request.POST)
        if form.is_valid():
            note = form.save()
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
            return redirect("note_detail", pk=note.pk)
    else:
        form = NoteForm(instance=note)
    return render(request, "notes/note_form.html", {"form": form, "editing": True})


@require_POST
def note_ask(request, pk):
    note = get_object_or_404(Note, pk=pk)
    form = QuestionForm(request.POST)
    context = {"note": note, "form": form}
    if form.is_valid():
        try:
            context["answer"], context["provider"] = answer_note(note.body, form.cleaned_data["question"])
        except SummaryError:
            context["error"] = "Could not answer. We could not verify the answer against this note. Please try again."
    return render(request, "notes/note_detail.html", context)


@require_POST
def note_tags(request, pk):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm()}
    try:
        names, context["tag_provider"] = generate_tags(note.body)
        with transaction.atomic():
            note.tags.set([Tag.objects.get_or_create(name=name)[0] for name in names])
    except SummaryError:
        context["error"] = "Could not generate tags. Existing tags are unchanged."
    return render(request, "notes/note_detail.html", context)


def collection(request):
    form = QuestionForm(request.POST if request.method == "POST" else None)
    context = {"form": form}
    if form.is_valid():
        try:
            result, context["provider"] = ask_notes(form.cleaned_data["question"])
            context["answer"], context["sources"] = result
        except SummaryError:
            context["error"] = "Search failed. Check provider availability and tool support."
    return render(request, "notes/collection.html", context)


def usage(request):
    rows = AIUsage.objects.order_by("-pk")
    stats = rows.aggregate(total=Count("pk"), successful=Count("pk", filter=Q(success=True)),
                           average=Avg("duration_ms"))
    return render(request, "notes/usage.html", {"rows": rows[:100], **stats})


@require_POST
def flashcards(request, pk):
    note = get_object_or_404(Note, pk=pk)
    context = {"note": note, "form": QuestionForm()}
    try:
        context["cards"], context["card_provider"] = generate_flashcards(note.body)
    except SummaryError:
        context["error"] = "Could not generate five flashcards. Please try again."
    return render(request, "notes/note_detail.html", context)
