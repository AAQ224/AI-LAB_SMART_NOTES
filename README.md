# AI for Django beginners: course code

| Folder | Used in |
| --- | --- |
| `lesson_02/` | Lesson 2: the next-word program |
| `lesson_06/notes_bugs/` | Lesson 6: a notes app with three bugs |
| `lesson_07/unsafe_view.py` | Lesson 7: unsafe code to review |
| `notes_app/` | Lessons 4, 5 and 7 to 19: the Django app you build on |
| `solutions/notes_app_finished/` | The finished app, to compare with yours |

You need Python 3.10 or newer.

## Set up (once)

Open a terminal in this folder.

Windows:

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

macOS or Linux:

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt

## Run the notes app

    cd notes_app
    python manage.py migrate
    python manage.py loaddata sample_notes
    python manage.py runserver

Open http://127.0.0.1:8000 in your browser. You should see three notes.
