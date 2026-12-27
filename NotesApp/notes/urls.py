from django.urls import path

from . import views

urlpatterns = [
    path("preferences/", views.preferences, name="preferences"),
    path("<int:pk>/flashcards/", views.flashcards, name="flashcards"),
    path("usage/", views.usage, name="usage"),
    path("ask/", views.collection, name="collection"),
    path("<int:pk>/tags/", views.note_tags, name="note_tags"),
    path("<int:pk>/ask/", views.note_ask, name="note_ask"),
    path("", views.note_list, name="note_list"),
    path("about/", views.about, name="about"),
    path("new/", views.note_create, name="note_create"),
    path("<int:pk>/", views.note_detail, name="note_detail"),
    path("<int:pk>/summarize/", views.note_summarize, name="note_summarize"),
    path("<int:pk>/delete/", views.note_delete, name="note_delete"),
    path("<int:pk>/edit/", views.note_edit, name="note_edit"),
]
