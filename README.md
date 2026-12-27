# AI for Django beginners: course code

| Folder | Used in |
| --- | --- |
| `lesson_02/` | Lesson 2: the next-word program |
| `lesson_06/notes_bugs/` | Lesson 6: a notes app with three bugs |
| `lesson_07/unsafe_view.py` | Lesson 7: unsafe code to review |
| `NotesApp/` | Lessons 4, 5 and 7 to 19: the Django app you build on |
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

    cd NotesApp
    python manage.py migrate
    # Optional on a fresh database only. Existing IDs may be overwritten.
    python manage.py loaddata sample_notes
    python manage.py runserver

Open http://127.0.0.1:8000 in your browser. You should see three notes.

## Smart Notes (lessons 15-19)

Use the activated environment above and run these commands from NotesApp.
Load sample_notes only on a fresh database, since fixture IDs can overwrite notes.

    python manage.py migrate
    python manage.py runserver

Configure environment variables or a local NotesApp/.env kept outside Git.
Process variables override .env. Supply GEMINI_API_KEY privately and set
GEMINI_MODEL to an accessible model supporting JSON schemas and function calls.
Never commit credentials. Example PowerShell session from NotesApp after setting the key
and applying migrations (replace the Gemini ID if needed).

    ollama pull qwen3:4b
    $env:AI_PROVIDER = "gemini"
    $env:GEMINI_MODEL = "gemini-2.5-flash"
    $env:OLLAMA_MODEL = "qwen3:4b"
    python manage.py runserver

Start Ollama first (ollama serve if the desktop service is stopped).
Use ollama ps during generation to inspect GPU placement. It depends on the
machine and model. The app does not force GPU allocation.

AI_PROVIDER defaults to gemini. Each step tries Gemini once, then Ollama
once on configuration, transport or validation failure. Set AI_PROVIDER=ollama
for local-only use. OLLAMA_MODEL defaults to qwen3:4b. Existing overrides
still apply. OLLAMA_URL defaults to http://localhost:11434/api/generate.
OLLAMA_CHAT_URL defaults to the sibling /api/chat endpoint.
GEMINI_TIMEOUT_SECONDS defaults to 20 and OLLAMA_TIMEOUT_SECONDS to 180.
Use whole seconds from 1 to 600. Invalid values use defaults. These are
transport timeouts per request. Synchronous fallback and two-step search
can take longer. Results and usage show the reported model version or tag
when available, otherwise the requested ID. Tags may be mutable.

Single-note answers require a JSON object with boolean found and strings
answer and evidence. A positive answer must be copied from a verbatim note
passage. A negative answer requires two empty strings and ends the search.
Invalid responses trigger fallback or a verification error. Exact matching
can reject translations or paraphrases. It cannot prove relevance or detect
every misleading quote. Separate thought fields are ignored and marked
reasoning or nested JSON is rejected. Review generated content before use.

- Open a note to summarize it or ask a question (1-500 characters after
  trimming). Check the answer and provider. Ask about a missing detail
  to check how the model handles gaps.
- Generate AI Tags replaces the saved tags only after validation (3-5
  unique normalized names, up to 64 characters each). Click a tag or
  combine the list filter with text search. Regenerate after editing.
- Ask My Notes (/ask/) requests a native search_notes call. The app
  accepts one read-only search with a literal keyword of up to 100
  characters. It searches titles and bodies and passes up to five newest
  matches with the first 3000 body characters each to a separate answer
  request. Each step can fall back independently. Only IDs from results
  can become links. Ollama must return a real tool call. Model support
  varies. No plain text is executed. Search can miss relevant passages.
- AI Usage (/usage/) shows overall attempts and the latest 100 records.
  Failures include configuration and validation errors. Durations include
  validation. Counts use prompt/candidate tokens for Gemini and prompt
  evaluation/evaluation counts for Ollama. Missing data shows Unavailable.
  For optional estimates set AI_PRICES_JSON to a JSON object keyed by
  provider (Gemini or Ollama), then exact model ID, then input and output
  numeric USD rates per million tokens. Use verified rates only. Estimates
  exclude separate thinking, cache or tier adjustments and are saved at
  request time. Usage records omit prompts, responses and keys.
- Generate Flashcards creates five temporary question/answer pairs.
  Click each question to reveal or hide its answer.

This lab has shared notes and usage with no user isolation. Run privately.
AI requests may send note text and questions to configured providers.
Review generated facts and language against the original. Only tags and
usage metadata persist. Tests mock AI providers and require no credentials.

    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test -v 2
    git diff --check
