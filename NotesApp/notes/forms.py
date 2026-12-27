from django import forms

from .models import Note


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["title", "body"]
        widgets = {"title": forms.TextInput(attrs={"dir": "auto"}),
                   "body": forms.Textarea(attrs={"dir": "auto"})}


class QuestionForm(forms.Form):
    question = forms.CharField(max_length=500, widget=forms.TextInput(attrs={"dir": "auto"}))
