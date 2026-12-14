# Medical Chatbot – Nile Crescent Medical Group

A working prototype of a bilingual (Arabic / English) AI assistant for a fictional hospital group.
Patients describe symptoms in their own words and get empathetic advice grounded in the hospital's
own medical guidance, then are guided to the right doctor at the right branch. Requests to *do*
something (book, list doctors, specialties or branches) return verified structured JSON instead of text.
Voice input is transcribed and handled like a typed message.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # then paste a free key from https://aistudio.google.com/apikey
uvicorn app.main:app --port 8000
```

Open **http://localhost:8000** for the chat UI, or **http://localhost:8000/docs** for the API.
The React UI is pre-built into `app/static`, so Node is only needed to change it. Add `?debug` to the URL (http://localhost:8000/?debug) to see the raw JSON behind every reply.

```bash
cd frontend && npm install
npm run dev      # hot-reload UI on :5173, proxies API calls to :8000
npm run build    # rebuilds app/static
```

Tests (offline, LLM stubbed): `pip install pytest httpx && pytest`

## Architecture

```
 React UI ──text──►  POST /chat ──► router LLM (intent + language + raw mentions)
    │                                   │
    └─audio─► POST /transcribe          ├─ medical ─► retrieve KB guidance ─► answer LLM ─► {"answer": "..."}
              (Gemini, WAV/MP3)         ├─ action ──► code resolves mentions against hospital data ─► {"action": ..., verified fields}
                                        └─ other ───► short LLM reply ─► {"answer": "..."}
```

| Part | Choice | Why |
|---|---|---|
| API | FastAPI | Small, typed, auto-generated docs at `/docs`. |
| UI | React + Vite, served by FastAPI | One repo, one URL. Patient-facing cards; raw JSON only in `?debug` mode. |
| LLM | Gemini `gemini-3.5-flash` (answers), `gemini-3.5-flash-lite` (routing) | Free tier, strong Arabic, multimodal. Called through Gemini's OpenAI-compatible endpoint, so any OpenAI-compatible provider can be swapped in via `.env`. |
| Speech-to-text | Gemini `gemini-3.5-flash-lite` with audio input | Same key; handles Egyptian/Gulf Arabic and English. The browser converts recordings to 16 kHz WAV. |
| Retrieval | Hybrid: `gemini-embedding-001` cosine + bilingual keyword match | Embeddings catch paraphrases; keywords keep short Arabic phrases precise and keep the bot grounded if the embedding call fails. KB vectors are computed once and cached. |
| Data | JSON files in `data/` | Zero setup for reviewers. |

### LLM understands, code decides

The LLM never writes an action payload. The router only classifies intent and extracts mentions
*verbatim* ("Dr. Sarah", "قلب", "alex"). `app/hospital.py` then resolves them with bilingual fuzzy
matching (Arabic letter normalisation, title stripping, partial names, aliases), and the JSON is built
only from dataset rows, with IDs a booking system needs. When a mention is ambiguous or unknown the bot
returns `select_doctor` / `unknown_branch` with **real** options instead of guessing.
The dataset deliberately has two Dr. Sarahs and two Dr. Omars to exercise this.

### Conversation context

Each `session_id` keeps the message history plus a small clinical context: the specialty suggested by the
last medical answer, the branch the user mentioned, and the doctors last offered. So
*"headache and fever"* → *"yes"* → *"Dr. Sarah"* books a neurologist without the user repeating anything.

### Safety

Every knowledge-base entry has a triage level (`self_care`, `routine`, `urgent`, `emergency`). When an
emergency entry matches (chest pain with breathlessness, stroke signs, severe abdominal pain), the answer
must open with ambulance / emergency-department guidance. Answers never diagnose or prescribe
prescription-only drugs.

## Response contract

Every `/chat` reply is `{"session_id": "...", "response": ...}` where `response` is exactly one of:

```jsonc
{ "answer": "conversational text in the user's language" }

{ "action": "book_appointment" | "list_doctors" | "list_specializations" | "list_branches"
          | "select_doctor" | "unknown_branch" | "unknown_specialty", ...verified fields }
```

Booking example:

```json
{
  "action": "book_appointment",
  "doctor_id": "DOC-001", "doctor_name": "Dr. Sarah Hassan", "doctor_name_ar": "د. سارة حسن",
  "specialty": "Neurology", "specialty_id": "SP-NEUR",
  "branch": "Cairo", "branch_id": "BR-CAI",
  "hospital": "Nile Crescent Medical Group - Cairo Branch", "hospital_id": "NCMG",
  "available_days": ["Mon", "Wed"]
}
```

`POST /transcribe` (multipart `file`, WAV or MP3) returns `{"transcribed_text": "..."}`; the UI then sends
that text to `/chat`. Plain lookups are also exposed as `GET /branches`, `/specializations?branch=`,
`/doctors?specialty=&branch=`.

## Prompt design

All prompts are in `app/prompts.py`; each call has one narrow job.

* **Router** (flash-lite, temperature 0): defines the six intents with examples, including the rule that a
  bare "yes / نعم / ايوه" after a booking offer means *book*. Extracts mentions verbatim, never translated,
  `null` when absent, "never invent". Output is JSON, parsed tolerantly; if the call fails the message is
  treated as medical so the user still gets a safe answer.
* **Medical answer** (flash): hospital persona, the retrieved guidance injected as the *only* permitted
  medical source with its triage level, emergency-first rule, 3–6 plain sentences, reply in the user's
  language, and end by offering an appointment with the suggested specialty (and branch, if known).
* **Small talk**: brief, warm, steers back to health and hospital topics.
* **Transcription**: verbatim, Arabic stays in Arabic script, no translation.

## Test dataset

AI-generated, fictional data:

* `data/hospital.json` – Nile Crescent Medical Group: 4 branches (Cairo, Alexandria, Riyadh, Dubai),
  11 specializations, 34 doctors with Arabic names, experience and available days.
* `data/medical_kb.json` – 32 bilingual symptom-guidance entries, each with specialty, triage level and
  English/Arabic keywords.

## Example conversations

See [`examples/`](examples/) for transcripts recorded against the live API.

## Project layout

```
app/
  main.py        FastAPI routes, serves the built UI
  chat.py        conversation engine (routing, handlers, sessions)
  hospital.py    dataset access + bilingual name matching
  retrieval.py   hybrid knowledge-base retrieval
  prompts.py     all LLM prompts
  clients.py     OpenAI-compatible clients (chat, embeddings, transcription)
  config.py      settings from .env
  static/        built React UI
frontend/        React source (Vite)
data/            hospital dataset + medical knowledge base
tests/           offline tests with the LLM stubbed
```

## Limitations

Prototype scope: sessions live in memory, bookings are returned as payloads rather than stored, and the
free Gemini tier has per-minute and daily request caps.
