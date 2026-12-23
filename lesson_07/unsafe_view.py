"""An AI wrote this view. It works, but do NOT use it.

Your job: find the problems. There are at least five.
"""

from django.db import connection
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

API_KEY = "my-secret-key-12345"


@csrf_exempt
def delete_note(request):
    note_id = request.GET["id"]
    with connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM notes_note WHERE id = {note_id}")
    return HttpResponse("Deleted note " + note_id)
