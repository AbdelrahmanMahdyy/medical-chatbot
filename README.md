# Nile Crescent Medical Group – AI Medical Assistant

A working prototype of a **bilingual (Arabic / English) AI assistant for a hospital group**.
Patients describe symptoms in their own words, by typing or by voice, and get empathetic guidance
grounded in the hospital's own medical knowledge base. The assistant then guides them to the right
doctor at the right branch. Requests to *do* something (book an appointment, find a doctor, list
specialties or branches) return **verified, structured data**, never free text, so a booking system
can act on it directly.

**▶ Live demo: [medical-chatbot-ashen.vercel.app](https://medical-chatbot-ashen.vercel.app)**
(add [`/?debug`](https://medical-chatbot-ashen.vercel.app/?debug) to see the JSON behind every reply). It runs on a free tier,
so the first request after a quiet spell can take a few seconds.

**Highlights**

- 🗣️ Arabic (Modern Standard and dialects such as Egyptian) and English, replying in the user's language
- 🎙️ Voice input: speak, and the transcript is processed like a typed message
- 📚 Answers grounded in the hospital's knowledge base through hybrid retrieval (embeddings + keywords)
- 🧠 Multi-turn context: *"headache and fever"* → *"yes"* → *"Dr. Sarah"* books a neurologist without repeating anything
- ✅ Hallucination-proof actions: the model interprets the request, **deterministic code resolves it**, and every doctor, branch and ID comes from real data
- 🚑 Safety triage: emergency symptoms always lead with ambulance / ER guidance
- 💸 Runs entirely on free cloud tiers with one API key, and no model downloads

## Screenshots

| | |
|---|---|
| **Welcome screen**<br>![Welcome screen](docs/screenshots/01-welcome.png) | **Symptoms to booking (English)**<br>![Symptoms to booking (English)](docs/screenshots/02-en-symptoms-to-booking.png) |
| **Symptoms to booking (Egyptian Arabic)**<br>![Symptoms to booking (Egyptian Arabic)](docs/screenshots/03-ar-symptoms-to-booking.png) | **Doctor and specialty lookups**<br>![Doctor and specialty lookups](docs/screenshots/04-en-lookups.png) |
| **Branches and doctors (Arabic)**<br>![Branches and doctors (Arabic)](docs/screenshots/05-ar-branches-and-doctors.png) | **Ambiguous name: asks instead of guessing**<br>![Ambiguous name: asks instead of guessing](docs/screenshots/06-ambiguous-doctor.png) |
| **Emergency triage (Arabic)**<br>![Emergency triage (Arabic)](docs/screenshots/07-ar-emergency.png) | **Voice input**<br>![Voice input](docs/screenshots/08-voice-input.png) |
| **Mobile, Arabic**<br>![Mobile, Arabic](docs/screenshots/09-mobile-ar.png) | |

---

## Contents

- [Screenshots](#screenshots)
1. [Launch the demo](#1-launch-the-demo)
   - [Deployment](#deployment)
2. [What to try](#2-what-to-try)
3. [Architecture](#3-architecture)
4. [Why this tech stack](#4-why-this-tech-stack)
5. [Why Gemini](#5-why-gemini)
6. [Prompt engineering strategy](#6-prompt-engineering-strategy)
7. [Response contract](#7-response-contract)
8. [Test dataset](#8-test-dataset)
9. [Quality and testing](#9-quality-and-testing)
10. [Roadmap: from prototype to production](#10-roadmap-from-prototype-to-production)
11. [Project layout](#11-project-layout)

---

## 1. Launch the demo

**Requirements:** Python 3.11+ and a free Gemini API key from
[Google AI Studio](https://aistudio.google.com/apikey). Node 20+ is only needed if you want to edit the UI.

```bash
git clone https://github.com/AbdelrahmanMahdyy/medical-chatbot.git
cd medical-chatbot

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # Windows: copy .env.example .env
# open .env and set GEMINI_API_KEY=...

uvicorn app.main:app --port 8000
```

Then open:

| URL | What |
|---|---|
| http://localhost:8000 | Patient chat UI (pre-built React app) |
| http://localhost:8000/?debug | Same UI with the raw JSON behind every reply, for reviewers |
| http://localhost:8000/docs | Interactive API docs (Swagger) |

**Developing the UI with hot reload**

```bash
uvicorn app.main:app --port 8000 --reload   # terminal 1: API, restarts on Python changes
cd frontend && npm install && npm run dev   # terminal 2: UI at http://localhost:5173
npm run build                               # rebuild the bundle served on :8000
```

**Tests** (offline, with the LLM stubbed): `pip install pytest httpx && pytest`

**Re-record the example conversations** against the live API:
`python scripts/generate_examples.py examples/voice_sample.wav`

### Deployment

The live demo runs on **Vercel's free Hobby plan** as a single Python serverless function: FastAPI
serves both the API and the pre-built UI from `app/main.py`, so there is one deployment, not two.

- Vercel is connected to this GitHub repo, so **every push to `main` redeploys** automatically.
- `GEMINI_API_KEY` is set as a Vercel environment variable, never committed.
- [`vercel.json`](vercel.json) raises the function time limit to 60 s; `.python-version` pins
  Python 3.12; `.vercelignore` keeps the UI source, docs and tests out of the bundle.
- Serverless instances have no shared memory and a read-only disk, so conversation state lives in
  the signed `session_id` (see [Architecture](#3-architecture)) and the embedding cache stays in memory.

To deploy your own copy: import the repo at [vercel.com/new](https://vercel.com/new), add
`GEMINI_API_KEY` under Environment Variables, and deploy. A [`Dockerfile`](Dockerfile) (port 7860)
is also included for container hosts such as Cloud Run, Render or Hugging Face Spaces:

```bash
docker build -t medical-chatbot .
docker run -p 7860:7860 -e GEMINI_API_KEY=... medical-chatbot
```

## 2. What to try

| Try saying | What happens |
|---|---|
| *I've had a severe headache and fever for two days* | Grounded advice with red flags, then an offer to book with Neurology |
| *yes* → *Dr. Sarah* | Lists the neurologists on staff, then books Dr. Sarah Hassan (Cairo) |
| *Book me with Dr. Omar* | Two doctors match, so it asks which one instead of guessing |
| *Who are the cardiologists at the Riyadh branch?* | Structured list of real doctors |
| *عندي ألم في الصدر وضيق في التنفس* | Arabic reply that opens with emergency instructions |
| 🎤 Press the mic and speak in Arabic or English | Transcribed, then answered like a typed message |

Full transcripts recorded against the live API are in [`examples/`](examples/).

## 3. Architecture

```
                         ┌──────────────────────────────────────────────────────────┐
 React UI ──text──────►  │ POST /chat                                               │
   │                     │   1. Router LLM ─► intent + language + raw mentions      │
   └─audio─► /transcribe │          │                                               │
     (WAV in browser)    │          ├─ medical ─► hybrid retrieval ─► answer LLM ─► {"answer"}
     Gemini audio ─► text│          ├─ action ──► resolver (code) ─► dataset ────► {"action", ...}
                         │          └─ other ───► short LLM reply ─────────────────► {"answer"}
                         │   Session memory: history + suggested specialty/branch   │
                         └──────────────────────────────────────────────────────────┘
```

**Request flow**

1. **Route.** A small, fast model classifies the latest message (in the context of the conversation)
   as `medical`, `book`, `list_doctors`, `list_specializations`, `list_branches` or `other`, detects
   the language, and extracts doctor / specialty / branch mentions *exactly as written*.
2. **Medical questions.** The recent user turns are matched against the knowledge base. The top
   entries, with their triage level and specialty, are injected into the answer prompt as the only
   allowed medical source. The specialty of the best match is remembered for booking.
3. **Actions.** `app/hospital.py` resolves mentions against the dataset with bilingual fuzzy matching
   (Arabic letter normalisation, title stripping, partial names, aliases). The response JSON is built
   from dataset rows only. Ambiguous or unknown mentions produce a clarification with real options.
4. **Memory.** Each `session_id` keeps the message history and a small clinical context (suggested
   specialty, chosen branch, last doctors offered), so short follow-ups work. The state travels inside
   the `session_id` itself (compressed and HMAC-signed so it can't be forged), so a conversation
   survives restarts and serverless cold starts without a database.

### Key design decision: language model for intent, code for facts

LLMs are excellent at understanding messy, multilingual input and unreliable at reproducing exact
records. So the LLM never writes an action payload. It only extracts what the user *said*. Code
then looks it up and builds the response. As a result, the assistant cannot return a doctor or ID
that isn't in the data. The dataset deliberately includes two Dr. Sarahs and two Dr. Omars to
show the assistant asking instead of guessing.

## 4. Why this tech stack

| Layer | Choice | Why | Alternatives considered |
|---|---|---|---|
| API | **FastAPI** (Python) | Typed request models, automatic OpenAPI docs, async file upload for audio, and the Python AI ecosystem | Flask (less typing and docs), Node/Express (weaker data/AI tooling) |
| Orchestration | **Plain Python** (`app/chat.py`) | The flow is a single router plus four handlers. Plain code is easier to read, test and debug than a framework at this size | LangGraph / LangChain: worth it once flows branch further (multi-step booking, tools) |
| LLM access | **OpenAI-compatible client** | One client for Gemini, OpenAI, Groq, Mistral, vLLM and others, so switching provider is a `.env` change | Vendor SDKs (lock-in) |
| LLM | **Gemini 3.5 Flash / Flash-Lite** | See [section 5](#5-why-gemini) | Claude, GPT, Llama / Qwen on Groq |
| Speech-to-text | **Gemini audio input** | Same key and model family; handles Arabic dialects; no extra service | Whisper (needs another provider or a local model) |
| Retrieval | **Gemini embeddings + keyword scoring, in memory** | 32 entries fit in memory; vectors are cached on disk; keywords keep short Arabic phrases precise and keep answers grounded if the embedding call fails | pgvector / Qdrant: the production path (see roadmap) |
| Data | **JSON files** | Zero setup for reviewers; easy to read and edit | SQLite / Postgres (production path) |
| UI | **React + Vite**, served by FastAPI | Fast to build, hot reload in development, and one URL / one process in the demo | Chainlit / Streamlit (quicker, but less control over a patient-facing UI) |

## 5. Why Gemini

- **Arabic quality.** Gemini handles Modern Standard Arabic and dialects well, which matters more
  than raw benchmark scores for this audience.
- **One key for everything.** Chat, audio transcription and embeddings come from one provider on one
  free key, so the demo costs nothing and setup takes about a minute.
- **Right-sized models per job.** `gemini-3.5-flash-lite` handles the frequent, simple calls (routing,
  transcription), and `gemini-3.5-flash` writes the patient-facing answers. This keeps latency and
  free-tier quota usage low.
- **No lock-in.** All calls go through the OpenAI-compatible API, so moving to Claude, GPT or a
  self-hosted model means changing `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` in `.env`.

The free tier has per-minute and daily caps and may use request data to improve Google's models.
That's fine for synthetic demo data, but **not for real patients**. See the roadmap.

## 6. Prompt engineering strategy

All prompts live in [`app/prompts.py`](app/prompts.py), so they can be reviewed and versioned like code.

**Router** (Flash-Lite, temperature 0)
- Defines each intent with concrete examples, including the rule that a bare *"yes / نعم / ايوه"* after a
  booking offer means *book*.
- Extracts mentions verbatim (no translating, no completing names), `null` when absent, and is told
  explicitly never to invent values.
- Returns a strict JSON shape. Parsing is tolerant (handles code fences and stray prose), and if routing
  fails the message is treated as medical, so the patient still gets a safe answer.

**Medical answer** (Flash, temperature 0.3)
- Persona: a caring, well-informed member of the hospital's staff who knows its branches.
- Grounding: the retrieved knowledge-base entries are injected as *the only permitted medical source*,
  with an explicit fallback to general safe advice when nothing matches.
- Safety rules: no diagnoses, no prescription-only drugs, and emergency guidance first whenever an
  `EMERGENCY` entry matches.
- Format: 3–6 conversational sentences in the user's language, with at most one clarifying question,
  ending with a natural offer to book the suggested specialty (and branch, if already known).

**Transcription:** verbatim, Arabic kept in Arabic script, no translation, empty output for silence.

### Best practices applied

| Practice | How it shows up here |
|---|---|
| **Single responsibility per prompt** | Routing, answering and transcribing are separate calls with small, focused prompts that are easy to test and tune |
| **LLM for language, code for facts** | Mentions are extracted by the model but resolved against the database by code |
| **Grounding over memorised knowledge** | Retrieved guidance is the only allowed source, and retrieval failures degrade gracefully |
| **Safety by construction** | Triage levels live in the data; emergency handling is a rule in the prompt, not something the model has to infer |
| **Right model, right temperature** | Deterministic routing at temperature 0 on a small model; slightly warmer answers on a stronger model |
| **Structured output with defensive parsing** | JSON contracts for routing and actions, tolerant parsing, and safe fallbacks on any error |
| **Language mirroring** | Language is detected per turn and passed explicitly to the answer prompt |
| **Clarify on ambiguity** | Ambiguous doctors or branches return real options instead of a best guess |
| **Prompts as code** | Prompts are versioned in one file and covered by tests that stub the LLM |

## 7. Response contract

`POST /chat` with `{"message": "...", "session_id": "optional"}` returns
`{"session_id": "...", "response": ...}`, where `response` is **exactly one** of:

A conversational answer:

```json
{
  "answer": "conversational text in the user's language"
}
```

Or a structured action, followed by its verified fields:

```jsonc
{
  "action": "book_appointment"
  // other actions: list_doctors, list_specializations, list_branches,
  //                select_doctor, unknown_branch, unknown_specialty
}
```

Booking example (every value comes from the dataset):

```json
{
  "action": "book_appointment",
  "doctor_id": "DOC-001",
  "doctor_name": "Dr. Sarah Hassan",
  "doctor_name_ar": "د. سارة حسن",
  "specialty": "Neurology",
  "specialty_id": "SP-NEUR",
  "branch": "Cairo",
  "branch_id": "BR-CAI",
  "hospital": "Nile Crescent Medical Group - Cairo Branch",
  "hospital_id": "NCMG",
  "available_days": ["Mon", "Wed"]
}
```

`POST /transcribe` (multipart `file`, WAV or MP3) returns `{"transcribed_text": "..."}`.
Read-only lookups are also available at `GET /branches`, `/specializations?branch=` and
`/doctors?specialty=&branch=`.

In this demo a booking is returned as a verified request payload. Nothing is stored and no slot is
reserved. That's the hand-off point to a real scheduling system (see the roadmap).

## 8. Test dataset

All data is fictional and AI-generated.

- [`data/hospital.json`](data/hospital.json): Nile Crescent Medical Group, with 4 branches (Cairo,
  Alexandria, Riyadh, Dubai), 11 specializations and 34 doctors. Each has an Arabic name, an ID,
  years of experience and available days, and branches and specialties have aliases such as
  "alex" and "قلب".
- [`data/medical_kb.json`](data/medical_kb.json): 32 symptom-guidance entries. Each has a
  specialty, a triage level (`self_care`, `routine`, `urgent`, `emergency`) and bilingual keywords.

## 9. Quality and testing

- **Offline tests** (`tests/`): dataset integrity, bilingual name matching, and full conversation flows
  (symptoms → "yes" → doctor choice, ambiguity, unknown names, Arabic lookups, router failure), all
  with the LLM stubbed so they're fast and deterministic.
- **Live examples** (`examples/`): recorded end-to-end against Gemini with `scripts/generate_examples.py`,
  covering the multi-turn booking, Arabic, lookups, an emergency and voice input.
- **Graceful failure:** provider errors return a clean `502` with a message; retrieval falls back to
  keywords; routing falls back to a safe medical answer.

## 10. Roadmap: from prototype to production

### LLM
- **Move to a paid tier with a data-processing agreement** (Gemini on Vertex AI, Claude or OpenAI
  enterprise) so patient data is never used for training. Pick a region close to users.
- **Add a model gateway** for retries, fallback to a second provider, rate limits and cost tracking per
  conversation.
- **Use native structured outputs / function calling** for the router, replacing the JSON-in-text
  parsing.
- **Stream responses** to the UI for faster perceived replies.
- **Run an evaluation suite** with a golden set of Arabic and English conversations, scored for
  intent accuracy, grounding, safety and language match, in CI on every prompt or model change.

### Knowledge base
- **Get content from clinicians**: write and review guidance with the hospital's doctors, with
  versioning and an approval workflow. Keep "last reviewed by" on every entry.
- **Use a vector database** (pgvector or Qdrant) with chunking, metadata filters (specialty, age
  group) and a re-ranker as the knowledge base grows past a few hundred entries.
- **Add an ingestion pipeline** for hospital PDFs and protocols, re-embedding on change.
- **Show citations**: keep the IDs of the guidance used for each answer, for auditing.

### Booking and hospital data
- **Integrate with the hospital's scheduling system** (HIS / EHR, ideally through FHIR
  `Appointment` / `Slot` resources), or an appointments database: real availability, slot holds,
  confirmation numbers, cancel and reschedule.
- **Confirm before writing**: show the chosen doctor, branch and time, and book only on an explicit "yes".
- **Patient identity**: phone number plus OTP (SMS or WhatsApp), and link to existing patient records.
- **Notifications**: confirmation and reminders by SMS, WhatsApp or email.
- **Sync data** for doctors, branches and schedules from the source system instead of JSON files.

### API keys and secrets
- Keep keys in a **secrets manager** (GCP Secret Manager, AWS Secrets Manager, Azure Key Vault), never
  in files or images, and inject them at runtime.
- **Rotate keys regularly**, use separate keys per environment (dev / staging / prod), and keep them
  scoped to the minimum APIs.
- **Set budget alerts and quotas** on the provider account, and rate limits per user and per IP on our API.
- Use a **backend-only key**: the browser never talks to the LLM provider directly (already true here).

### Security, privacy and compliance
- Comply with health-data rules in each market: **Egypt PDPL, Saudi PDPL (SDAIA), UAE PDPL /
  DoH and DHA rules**, and HIPAA-style controls if serving US patients.
- **Collect only the data needed**, encrypt it in transit and at rest, set retention limits, and give
  patients a clear consent and disclaimer.
- **Redact PII** in logs, keep audit trails for bookings, and add authentication for any staff tools.
- **Clinical safety review**: a doctor signs off on prompts and emergency rules; out-of-scope and
  self-harm messages are escalated to humans or hotlines.

### Infrastructure and operations
- **Containerise** (Docker) and deploy to a managed platform (Cloud Run, ECS, Azure Container Apps)
  behind HTTPS and a CDN for the UI.
- **Persist sessions** in Redis or Postgres: the signed-token approach used in the demo works across
  instances, but a server-side store is needed for audit trails, size limits and revoking sessions.
- **Observability**: structured logs, traces of each LLM call (latency, tokens, cost), dashboards and
  alerts, plus a feedback button for patients.
- **CI/CD**: tests and evals on every pull request, staging before production.

### Product
- Channels such as WhatsApp and the hospital's mobile app; spoken replies (text-to-speech) for
  accessibility; handover to a human agent; analytics on common symptoms and booking conversion.

## 11. Project layout

```
app/
  main.py         FastAPI routes; serves the built UI
  chat.py         conversation engine: routing, handlers, sessions
  hospital.py     dataset access + bilingual name matching
  retrieval.py    hybrid knowledge-base retrieval
  prompts.py      all LLM prompts
  clients.py      OpenAI-compatible clients (chat, embeddings, transcription)
  config.py       settings from .env (models, providers)
  static/         built React UI
frontend/         React + Vite source
data/             hospital dataset + medical knowledge base
examples/         recorded conversations + voice sample
scripts/          example recorder
tests/            offline tests (LLM stubbed)
vercel.json       Vercel function settings (live demo)
Dockerfile        container image for other hosts
```

---

*All hospital data in this repository is fictional. This prototype provides general guidance only
and is not a substitute for professional medical advice.*
