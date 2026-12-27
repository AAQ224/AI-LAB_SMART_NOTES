# Smart Notes AI

A bilingual Django notebook with evidence-backed answers, collection search,
five-card study sessions and a provider dashboard. Follow the setup and run
commands below. Run python manage.py migrate to add the nullable AI Usage error code (0004).

## Using the workspace

- Switch between grid and list, search with /, or press Alt + N to write.
  Choose a tag to narrow a search. The sidebar collapses on small screens.
- Choose Arabic or English in the header. Django stores the language in a
  cookie. The settings dialog offers light, dark and system themes. Layout
  and theme preferences stay in localStorage.
- AI forms use Fetch with Django CSRF tokens and retain a normal POST fallback.
  Conversations survive reloads in the current Django session. Copy works on localhost or HTTPS with clipboard permission.
  Flip cards, move between them or shuffle for another review.
- Filter AI Usage by provider, operation and outcome. Success bars, mean
  latency and totals include all matching attempts. Only the newest 100
  appear in the table. Token sums include known counts only. One action
  can trigger several attempts, including tool calls and fallback.
- Run locally with DEBUG enabled for development only. Never expose the
  shared notebook or Django debug pages publicly.

## Interface implementation

Django templates and includes live in NotesApp/notes/templates/notes.
The design tokens in static/notes/app.css define surfaces, indigo actions,
mint navigation, spacing, rounded panels and reduced motion. The compiled assets, IBM Plex Sans Arabic and license notices ship
under notes/static/notes. No CDN, npm or internet connection is needed to
render the UI. For local inference install the Ollama model beforehand.
Gemini requires network access.

- Tailwind CSS 4 and [Flowbite](https://flowbite.com/docs/components/chat-bubble/)
  (MIT) provide utilities, the provider dropdown and the chat layout reference.
- [Preline UI](https://github.com/htmlstreamofficial/preline) powers chart
  collapse under MIT and the Preline UI Fair Use License. The Django layout
  and application behavior are specific to Smart Notes.
- Chart.js (MIT) renders the last 40 filtered durations. Hover for values.
  Lucide (ISC and bundled MIT notices) supplies icons. IBM Plex Sans Arabic
  (OFL 1.1) ships locally in three weights via Fontsource.
- [21st.dev Chat Input](https://preview.21st.dev/%40Alwurts/components/chat-input)
  (MIT) informed the expanding composer interaction. No React code is shipped.

From NotesApp, use Node 22 with npm ci and npm run build after editing
ui.js, ui.css or utility classes. The build regenerates ui.js, ui.css,
fonts and licenses.txt in the static folder. app.js and app.css are
application sources. Run python manage.py test notes.browser_checks with
Node and Edge on Windows, or Playwright Chromium on other platforms.
It uses a separate database, mocks Ollama, blocks external requests and
saves smart-*.png screenshots in the system temp directory.

## Sessions and routing

Use the header dropdown for Auto (Gemini first), Gemini only or Ollama
only. An explicit selection overrides AI_PROVIDER in that session. The
server alone configures endpoints. A successful empty result ends the
operation. The attempt trail shows actual calls and validation outcomes.
Usage distinguishes timeout, limit, auth, server, invalid, connection and
configuration errors. Historical rows have no error code.

The Gemini SDK uses milliseconds and one total attempt. Clients are
reused on the same worker thread. Auto skips Gemini for 60 seconds after
four consecutive failures of the same category in one session. Invalid
model output is handled per operation and does not trip this availability
breaker. Configure GEMINI_BREAKER_THRESHOLD and GEMINI_BREAKER_SECONDS
(1–600). Explicit Gemini selection bypasses the pause. Valid primary
summaries, tags and flashcards use a 15-minute Django memory cache scoped
to session, note ID, title, body, operation, provider mode and configuration.
Changing the note changes its key. Cache hits create no billable attempt.
Fallback responses are not cached so Auto can recover.

Each note and /ask/ has independent history. Enter submits, Shift+Enter
adds a line, Retry resubmits a question, and New chat clears that thread.
Stop waiting aborts browser fetch only. Server work, session writes and
billing may continue. The session holds up to six chats of twelve turns
each. The latest three turns (500 question and 240 answer characters each)
are untrusted context. For single-note questions over 12,000 note characters,
four relevant overlapping windows are selected. Evidence must occur both
in the supplied text and the original. Selection can miss facts.

Django database sessions use browser cookies and a sliding idle limit.
Set SESSION_IDLE_SECONDS in the server process before startup (default 1800).
Browser session restore may restore cookies. Schedule python manage.py
clearsessions to remove expired server rows. No chat table or browser
storage is used for transcripts. Session isolation does not restrict access
to the shared notes themselves.

Arabic translations and their compiled catalog ship in notes/locale.
After editing django.po, run python manage.py compilemessages -l ar inside
NotesApp with GNU gettext installed. Keep dynamic operation names and
provider error translations when updating the catalog.

## Course folders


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
GEMINI_TIMEOUT_SECONDS defaults to 20 in Auto and 60 in Gemini only.
OLLAMA_TIMEOUT_SECONDS defaults to 180.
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
  accepts one read-only search with up to 100 characters of keywords.
  It ranks partial title and body matches by keyword count then recency,
  passing up to five notes with the first 3000 body characters each to a separate answer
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
Review generated facts and language against the original. Tags and usage metadata persist. Chats expire with the session. Tests mock AI providers and require no credentials.

    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test -v 2
    git diff --check
