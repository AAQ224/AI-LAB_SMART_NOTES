from django.urls import path

from . import views

urlpatterns = [
    path("", views.note_list, name="note_list"),
    path("about/", views.about, name="about"),
    path("new/", views.note_create, name="note_create"),
    path("<int:pk>/", views.note_detail, name="note_detail"),
    path("<int:pk>/summarize/", views.note_summarize, name="note_summarize"),
    path("<int:pk>/edit/", views.note_edit, name="note_edit"),
]
