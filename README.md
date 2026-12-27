# Smart Notes AI

**An AI-powered personal knowledge assistant built with Django.**

Smart Notes AI turns ordinary notes into an interactive learning and knowledge-management workspace. It combines cloud-based AI with local inference, allowing users to summarize notes, ask context-aware questions, generate tags, and create study flashcards.

Developed as part of the **AI Introduction — AI for Django Beginners** course at Tuwaiq Academy, then extended into a bilingual, responsive application with provider routing, session-based conversations, usage analytics, and automated tests.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-Web%20Framework-092E20?logo=django&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini-4285F4?logo=googlegemini&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-Qwen3%204B-111111?logo=ollama&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-UI-06B6D4?logo=tailwindcss&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-91%20passed-brightgreen)

## Features

| Feature | Description |
| --- | --- |
| Smart Notes | Create, edit, delete, browse, search, and filter notes by generated tags. |
| AI Summarization | Generate, save, and regenerate a concise three-point summary in the language of the note. |
| Ask a Note | Ask follow-up questions in a dedicated conversation using note content and metadata as evidence. |
| Ask My Notes | Ask questions across multiple notes using a read-only search tool and linked sources. |
| AI Tags | Generate and validate 3–5 unique tags, then save and filter notes by those tags. |
| Flashcards | Generate five interactive question-and-answer cards for active recall. |
| Provider Selection | Choose Auto, Gemini only, or Ollama only. |
| Automatic Fallback | Switch from Gemini to local Ollama when eligible cloud requests fail. |
| AI Usage | Review model names, request status, response duration, token counts, and estimated costs when configured. |
| Responsive Interface | Grid/list views, modern cards, collapsible navigation, split-pane conversations, and focus mode. |
| Localization | Arabic and English interfaces with RTL/LTR layout support. |
| Personalization | Light, dark, and system themes; locally bundled frontend assets. |

## Final course requirements

| # | Requirement | Verified behavior |
| --- | --- | --- |
| 1 | Search | Matches words in either the title or the body. |
| 2 | Edit | Saves the changed title and body on the same note. |
| 3 | Delete | The card and detail page open a confirmation dialog naming the note. Cancel or Escape keeps it. Only a confirmed POST with a valid CSRF token deletes it. |
| 4 | Summarize | Saves three validated points on the note and reloads them on subsequent visits. |
| 5 | Friendly AI errors | Localized messages explain generation failures. |
| 6 | Ask about a note | Checks answers against the selected note and its metadata. |
| 7 | Suggest tags | Validates suggestions and saves the note's tag relationships. |
| 8 | Ask my notes | Searches the collection with a read-only tool and links to source notes. |
| 9 | Student feature | Five interactive flashcards let the reader reveal answers for self-testing. |

Migration `0005` adds `Note.summary` (JSON) and `summary_hash` while preserving existing notes. Run `python manage.py migrate` from `NotesApp`. Existing notes start with an empty summary. Saved summaries survive cache expiry and server restarts. Changing the body displays a warning until the summary matches the text again. **Regenerate summary** bypasses cached results. Failed generation leaves the previous summary intact.

Deletion removes the note and its tag links, clears its indexed cache entries, and removes its conversation and collection turns citing it from the current session. Other notes and shared tags remain. Other browser sessions retain their own history until cleared or expired.

## AI Architecture

```mermaid
flowchart TD
    A["User / Django templates"] --> B["Django views and validation"]
    B --> C["AI service"]
    C --> D{"Eligible cached result?"}
    D -->|Yes| H["Return validated result"]
    D -->|No| E{"Provider mode"}
    E -->|Auto| F["Gemini"]
    E -->|Gemini only| F
    E -->|Ollama only| G["Ollama / Qwen3 4B"]
    F -->|Eligible failure in Auto| G
    F --> I["Output validation"]
    G --> I
    I -->|Valid| H
    I -->|Invalid or unavailable| J["Safe error message / eligible fallback"]
    C --> K["AI usage records"]
    B --> L["Django ORM / SQLite"]
```

### Reliability and performance

- Gemini is the default cloud provider; Qwen3 4B runs locally through Ollama.
- Auto mode uses a fallback strategy and a configurable circuit breaker to reduce repeated waiting when Gemini is unavailable.
- Request timeouts are configurable; provider attempts are bounded.
- Eligible generated summaries, tags, and flashcards are cached for up to 15 minutes, with invalidation when note content changes.
- Structured outputs are validated before being displayed or saved.
- Note questions require supporting evidence from note content or metadata. Evidence checks reduce hallucinations but cannot guarantee semantic correctness.
- Real tool calling is used to search notes. Tool inputs, result limits, and returned sources are checked.
- Only final AI outputs are displayed; internal thinking is not used as the answer.

### Conversation sessions

Each note has its own temporary conversation, separate from the global Ask My Notes conversation. Refreshing the page retains the conversation within the session, and **New Chat** clears the selected conversation.

The application limits stored conversations, message history, and context sent to the model. Sessions have an inactivity timeout (30 minutes by default) and are configured to expire when the browser session ends, subject to browser session-restoration behavior.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, Django, Django ORM |
| Database | SQLite |
| AI | Google Gen AI SDK, Gemini, Ollama, Qwen3 4B |
| Integration | REST/HTTP requests, JSON Schema, Function Calling |
| Frontend | Django Templates, HTML, Tailwind CSS, Flowbite, Vanilla JavaScript |
| UI components | Preline UI, Lucide, IBM Plex Sans Arabic |
| Analytics | Chart.js |
| Localization | Django internationalization (i18n) |
| Testing | Django TestCase, unittest.mock, Playwright |
| Configuration | python-dotenv, environment variables |
| Version control | Git and GitHub |

Visual treatments are inspired by selected components from Magic UI, 21st.dev, Uiverse, and Aceternity UI. The effects are adapted to the existing Django frontend without a React runtime.

## Getting Started

### Prerequisites

- Python 3.13 (the development environment used for this project)
- Git
- A Gemini API key for cloud inference, if using Gemini
- Ollama for local inference, if using the local provider or automatic fallback
- Node.js and npm only when rebuilding the frontend assets

### 1. Clone and install

```powershell
git clone https://github.com/AAQ224/AI-LAB_SMART_NOTES.git
cd AI-LAB_SMART_NOTES

python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

cd NotesApp
```

On Linux/macOS, activate the environment with `source venv/bin/activate` before entering `NotesApp`.

### 2. Configure environment variables

Create your own `NotesApp/.env` file. Never commit real keys.

Example configuration (replace the placeholder locally):

```dotenv
AI_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-helium

OLLAMA_MODEL=qwen3:4b
GEMINI_TIMEOUT_SECONDS=20
OLLAMA_TIMEOUT_SECONDS=180
```

The Gemini model above is the model used during this project's development. Select a model available to your own Gemini account. The timeout values are examples; consult the current AI service configuration for mode-specific defaults and additional settings.

For local-only operation, select Ollama only in the interface or configure `AI_PROVIDER=ollama`. Gemini credentials are not required to run local inference.

### 3. Set up the local AI provider (optional)

Install Ollama from its [official website](https://ollama.com/download), then run:

```powershell
ollama pull qwen3:4b
ollama list
```

Make sure Ollama is running before selecting the local provider. You can inspect an active model with:

```powershell
ollama ps
```

The Qwen3 4B model was tested locally on a laptop with an Intel Core i7-9750H, 16 GB RAM, and an NVIDIA GTX 1660 Ti with 6 GB VRAM. Performance and GPU offloading depend on available hardware, runtime settings, and context size.

### 4. Initialize and run Django

From the `NotesApp` directory:

```powershell
python manage.py migrate
python manage.py runserver
```

For a fresh development database, you can optionally load the original sample fixture if it is included in your checkout:

```powershell
python manage.py loaddata sample_notes
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

Frontend assets are bundled locally. When modifying frontend dependencies or styles, follow the scripts defined in the project's `package.json` and use the committed lockfile to reproduce the build.

## Application Pages

| Route | Description |
| --- | --- |
| `/` | Browse, search, and filter notes |
| `/new/` | Create a note |
| `/<id>/` | Read a note, chat with AI, summarize, generate tags and flashcards |
| `/<id>/edit/` | Edit a note |
| `/<id>/delete/` | Confirmed POST with CSRF protection |
| `/ask/` | Ask questions across notes |
| `/usage/` | AI usage and performance dashboard |
| `/about/` | Application information |

## Development and Testing

Run the following commands from `NotesApp`:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
git diff --check
```

**Latest reported development result: 91 passing Django tests.**

The test suite covers core note functionality, AI provider fallback, structured output validation, tool calling, evidence validation, session isolation, cache behavior, localization, and usage tracking. AI calls are mocked in automated tests to avoid external dependencies and API charges.

Browser checks reported during development include responsive layouts down to 320 px, dark/light themes, RTL/LTR, conversation interactions, split-pane controls, flashcards, and offline frontend assets.

## Project Organization

```text
AI-LAB_SMART_NOTES/
├── README.md
├── requirements.txt
├── lesson_02/
├── lesson_06/
├── lesson_07/
└── NotesApp/
    ├── manage.py
    ├── config/                 # Django settings and URL configuration
    ├── ai_demo.py              # Claude API learning example
    ├── ai_demo_gemini.py       # Gemini API learning example
    ├── ai_demo_ollama.py       # Local inference learning example
    └── notes/
        ├── models.py          # Notes, tags, and AI usage
        ├── forms.py
        ├── urls.py
        ├── views.py
        ├── services/          # AI integration, search, usage tracking
        ├── migrations/
        ├── templates/notes/
        ├── static/notes/
        ├── locale/
        └── test*.py
```

This is a simplified layout highlighting the main application modules.

## Privacy, Security, and Limitations

- Keep API keys in environment variables and exclude `.env` from Git.
- AI actions use POST requests, CSRF protection, and validated inputs.
- Search tools have read-only access to notes; note content is treated as untrusted data.
- Usage records are designed to avoid storing note text, questions, answers, and API keys.
- Cloud AI may receive note content or relevant excerpts. Choose Ollama only when you want to keep inference local.
- Local inference and frontend interactions can work without an internet connection after required models and assets are installed.
- Gemini depends on network connectivity, model availability, and API quotas; it may incur charges. Ollama response times depend on local hardware.
- Cost estimates are only shown when appropriate rates and token counts are available.
- The application is a local learning and portfolio project. Notes are not yet isolated by authenticated user accounts; do not deploy it publicly with sensitive information without adding access controls and production security settings.
- AI-generated answers, tags, and flashcards may contain errors. Verify important information against the source notes.

## Course and Learning Outcomes

This project builds on the 19-lesson [AI Introduction](https://t-python-4-oct.github.io/AI-INTRODUCTION/) course at Tuwaiq Academy.

Key learning outcomes include:

- Integrating cloud and local large language models with Python and Django
- Designing prompts, structured outputs, and real tool calls
- Building reliable AI services with fallback, caching, and error handling
- Grounding answers in application data and validating generated outputs
- Tracking tokens, latency, model usage, and optional costs
- Testing AI applications with mocked external services
- Designing accessible, bilingual and responsive frontend experiences

## Credits

- Tuwaiq Academy — AI Introduction course and Smart Notes lab foundation
- Google Gemini and Ollama — AI providers
- Open-source UI libraries, fonts, and component references listed above

Third-party libraries and assets retain their respective licenses. Refer to the repository's dependency and attribution files for the applicable notices. No blanket license for the entire lab is asserted here.

## Author

**Abdulrahman Abdulaziz Al-Qahtani**  
Computer Science graduate | Full-stack Python/Django developer

[GitHub — AAQ224](https://github.com/AAQ224)
