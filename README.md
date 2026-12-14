# Medical Chatbot – Nile Crescent Medical Group

Prototype of a bilingual (Arabic / English) AI assistant for a fictional hospital group. Patients describe
symptoms and get grounded, empathetic advice, then are guided to book with the right doctor at the right branch.

> Work in progress. Step 1 (dataset + skeleton) is done; the chat endpoint lands in step 2.

## Stack (all cloud, all free tiers)

| Part | Choice |
|---|---|
| API | FastAPI |
| Chat LLM | Groq (`llama-3.3-70b-versatile`), via the OpenAI-compatible API |
| Speech-to-text | Whisper large-v3 on Groq |
| Knowledge-base embeddings | Gemini `gemini-embedding-001` (optional; keyword fallback without it) |

Any OpenAI-compatible provider can be swapped in through `.env`.

## Data

* `data/hospital.json` – the group, 4 branches (Cairo, Alexandria, Riyadh, Dubai), 11 specializations, 34 doctors,
  with Arabic names, aliases and IDs. Includes deliberately similar names (two Dr. Sarahs, two Dr. Omars) to test matching.
* `data/medical_kb.json` – 32 symptom guidance entries, each tagged with a specialty and a triage level
  (`self_care`, `routine`, `urgent`, `emergency`) and bilingual keywords.

All data is AI-generated test data.

## Run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # add your Groq (and optionally Gemini) key
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs. Tests: `pip install pytest httpx && pytest`.
