# DocMind

[![CI](https://github.com/haseebcs6687/Docmind/actions/workflows/ci.yml/badge.svg)](https://github.com/haseebcs6687/Docmind/actions/workflows/ci.yml)

A RAG "Chat With Your Documents" knowledge agent for legal workflows that cites its sources and says so when the documents do not cover a question.

DocMind is configured with a fictional law firm demo dataset (**Sterling & Rauf Law Associates**, Lahore, Pakistan). Staff and clients can query legal documents (fee schedules, brochures, SOPs, policies, engagement letters, FAQs, and commercial contracts) and receive answers citing files and pages. If a topic is not in the documents, DocMind is built to answer that it could not find it.

---

## Screenshots

Taken from the app running locally in demo mode. The activity on the insights page is seeded demo data, not real usage.

| Chat | Documents |
| :---: | :---: |
| ![Chat page with suggested questions](docs/screenshots/desktop-chat.png) | ![Indexed sample documents](docs/screenshots/desktop-documents.png) |
| **Contract analyzer** | **Knowledge insights** |
| ![Contract analyzer](docs/screenshots/desktop-contracts.png) | ![Insights dashboard with seeded demo activity](docs/screenshots/desktop-insights.png) |

<img src="docs/screenshots/mobile-chat.png" alt="Chat page on a 390px wide screen" width="260">

There is no hosted demo. [`docs/DEPLOY.md`](docs/DEPLOY.md) describes deploying to Hugging Face Spaces.

> [!NOTE]
> **Data privacy**: on the unpaid tier of the Gemini API, Google's terms allow submitted content to be reviewed and used to improve its products. Do **not** upload real client files, contracts or personal data with a free-tier key.

---

## Key Features

- **Strict Source Citations**: Every factual claim is backed by citations to specific document files and page/section numbers.
- **Dual Anti-Hallucination Guardrails**: Retrieval similarity score gating (threshold 0.65) combined with structured JSON schema verification (`found: bool`, `used_sources: list[int]`).
- **Draft Client Reply (Staff-Only)**:
  - **Grounded Email Drafting**: Drafts concise, professional emails from law firm staff to clients using ONLY verified RAG answers and cited source passages (under 170 words, no promises, guarantees, or hallucinated facts).
  - **Automated Numeric Faithfulness Check**: Extracts and normalizes numeric tokens (amounts like PKR 5,000, percentages like 2%, day counts like 7 days, times like 9:30 AM; excluding calendar years, dates, and names) and compares them with the cited sources. Flags any unverified figures in an interactive amber alert card.
  - **Tone & Personalization Options**: Choose between Formal and Friendly tone, customize client name and staff sender name, optionally cite document names, and download the finalized reply as a `.txt` file.
  - **Server-Side Role Guard & Rate Limits**: Restricted to Staff mode (ghost button is absent in Client mode; core function raises `DraftAccessError`); protected by session limit (`MAX_DRAFTS_PER_SESSION=15`) and a 3-second cooldown.
- **Research Memo Export (Staff & Client)**:
  - **Instant DOCX Generation**: Generates a professional Microsoft Word research memo (`.docx`) summarizing all answered findings, cited documents with relevance match percentages, verbatim italicized snippets, and an "Open items" section for unresolved queries.
  - **Zero API Calls**: Generated purely in memory from in-session messages using `python-docx` (0 Gemini embedding calls, 0 generation calls, 0 vector store queries).
  - **Structured Document Architecture**: Features firm branding, 2-column metadata table (Date, Prepared by, View, Questions answered), findings headings, open items bullet list, legal disclaimer, and dynamic Word page number footer.
  - **Strict Session Privacy**: Client view memos only include content displayed in the client's session, preventing staff policy leaks.
- **Contract Key-Terms Analyzer (Staff-Only)**:
  - **14 Predefined Contract Fields**: Automated extraction of `contract_type`, `parties`, `effective_date`, `term`, `renewal`, `payment`, `late_payment`, `termination`, `liability`, `confidentiality`, `governing_law`, `dispute_resolution`, `signatories`, and `force_majeure` with strict schema definitions injected into prompt instructions.
  - **Quote-Verified Citation Verification**: Extracted quotes are rigorously verified against original document units using whitespace/case normalization and multi-fragment splitting (`...`, `…`, `\n`, `. `). Chunks with verbatim quotes found in source text receive green `Quote verified` status chips; unverified or altered quotes are explicitly flagged with red `Unverified` status chips.
  - **In-Memory & Indexed Analysis**: Analyze indexed contracts from the vector store or upload unindexed `.pdf`, `.docx`, or `.txt` contracts directly for in-memory analysis (0 embedding calls, 0 vector store pollution).
  - **Role-Based Isolation**: Dynamic navigation completely hides the Contract Analyzer page (`:material/gavel:`) from Client mode; only authenticated Staff users can access it.
  - **CSV Export with Injection Protection**: Export extracted terms to CSV with formula injection sanitization (escaping cells starting with `=`, `+`, `-`, or `@`).
  - **Modern Dashboard UI**: 4 pastel stat cards (Fields Found, Quote Verified, Not Stated, Unverified), responsive results table with muted verbatim quote snippets, soft amber tint on unstated terms, latency captions, and legal disclaimer callouts.
- **Knowledge Insights & Telemetry Dashboard (Staff-Only)**:
  - **Knowledge Gaps Clustering**: Telemetry records substantive query events in SQLite (WAL mode) and automatically clusters unanswered questions (`not_found` events) using exact text matching and float16 vector cosine similarity (`GAP_CLUSTER_COSINE=0.62` or token Jaccard fallback).
  - **Actionable Content Recommendations**: Recommends whether to *"Add new content"* (similarity < 0.55) or *"Expand an existing document"* (0.55 <= similarity < 0.65).
  - **CSV Export with Injection Protection**: Downloadable gaps report with spreadsheet formula injection protection (escaping `=`, `+`, `-`, `@`, `\t`, `\r`).
  - **Strict Privacy Guarantees**: Automatic PII redaction of emails, Pakistani/international phone numbers, CNICs, and 9+ digit runs. Query vectors are stored strictly for `not_found` queries to enable gap clustering; answered and error events store `NULL` in the vector column. No IP addresses, user agents, answer text, or document content are ever logged.
  - **Deterministic Demo Activity**: Pre-packaged seed data (`data/demo_activity/`) enables realistic demo activity seeding (~136 queries over 14 business days, 9:00 - 18:00 PKT) with **zero API calls**.
  - **Modern UI Visualization**: 4 pastel stat cards (Total Queries, Answer Rate, Knowledge Gaps, Avg Latency), daily stacked bar chart, Knowledge Gaps table, Most Asked Questions, and Document Utilization.
- **Role-Based Document Access Modes (Staff / Client)**:
  - **Client Mode**: Strict access partition allowing retrieval and citations only from 4 public/client-facing documents (`Fee_Schedule_2026.pdf`, `Practice_Areas_Brochure.pdf`, `Client_FAQ.txt`, `Client_Engagement_Letter_Template.docx`). Read-only document browser with management controls hidden.
  - **Staff Mode**: Unrestricted access across all operational policies, intake SOPs, compliance guidelines, and commercial contracts (`Client_Intake_SOP.pdf`, `Confidentiality_and_Data_Policy.pdf`, `Master_Services_Agreement_Northgate.pdf`, `Commercial_Lease_Agreement_Gulberg_Office.docx`), plus full document upload, batch indexing, metadata editing, deletion, and contract analysis controls.
  - **ChromaDB Native Where Filtering**: Access boundaries enforced at retrieval time using ChromaDB `$in` and `$and` clauses (never leaked into LLM context).
  - **Practice Area Filtering**: Multi-select filter to optionally restrict queries to specific practice domains (`General`, `Billing & Fees`, `Contracts`, `Operations`, `Compliance & Data`, `Family Law`, `Property`, `Corporate`).
  - **Zero-Cost Metadata Updates & Migration**: Source metadata (`visibility`, `practice_area`) can be updated or migrated from `manifest.json` in place without re-embedding (0 Gemini embedding calls).
- **Citation Precision Capping**: Validated citations are sorted descending by retrieval similarity score and capped at `MAX_CITATIONS=3` to guarantee high-signal attribution.
- **Multi-Turn Chat with Query Rewriting**: Follow-up questions referencing previous context ("what about associates?", "is it refundable?") are automatically resolved into standalone search queries.
- **Rule-Based Small-Talk Filter**: Instant canned responses for greetings, thanks, goodbyes, and capabilities with 0 latency and 0 API calls.
- **Incremental & Deterministic Indexing**: Files are fingerprinted with SHA-256 hashes to prevent redundant embeddings.
- **Reliability & Early Failover**: Single observable retry layer with bounded latency, exponential backoff with jitter, hard total time budget (60s), and SDK internal retries disabled (`HttpRetryOptions(attempts=1)`). Bounded primary phase (`GEN_PRIMARY_ATTEMPTS=2`, <= 30s) automatically triggers early failover to `GEMINI_FALLBACK_MODEL` (`gemini-3.8-flash`) upon transient 503 or timeout errors.
- **In-Process Answer Caching**: Fast TTL caching (30 minutes) keyed by query and vector store fingerprint; cached responses return instantly (0.0 ms, 0 API calls) and invalidate automatically when documents change.
- **Public Demo Quota Guards**: Session-level cooldown (3.0s between questions) and ceiling (40 questions/session), plus pre-upload chunk estimation guards (300 chunks/batch, 1,500 total chunks) to prevent quota exhaustion.
- **Public Demo Mode & Zero-API Shared Index**:
  - **Instant Zero-API Startup**: Pre-indexed sample corpus (`data/demo_index/` with 97 chunks and precomputed float32 vectors) imported in milliseconds on initial launch with **0 Gemini API calls**.
  - **Session-Private In-Memory Uploads**: Users can upload their own `.pdf`, `.docx`, or `.txt` documents to query alongside the firm knowledge base. Uploads live exclusively in ephemeral in-memory Chroma collections isolated by browser session UUID, protected by per-session caps (3 files, 120 chunks, 5 MB/file) and automatic 2-hour TTL cleanup.
  - **Daily Quota Budget Guards**: SQLite-backed budget tracker enforcing daily demo limits (200 questions/day, 150 upload embedding chunks/day on Pacific time calendar) with friendly error handling before any API calls are made.
  - **Read-Only Core Protection & Privacy Masking**: In demo mode, the shared sample corpus is completely immutable (`StoreReadOnlyError`), destructive UI controls are hidden, and session upload filenames are automatically masked to `[uploaded document]` in analytics telemetry.
- **Modern Streamlit UI**: Clean dashboard theme featuring a near-black sidebar (`#0F1117`) with workspace navigation pills and live corpus stats, light grey workspace (`#F5F6F8`), white rounded cards, pastel stat cards, responsive chat interface with starter questions, expandable source previews with relevance percentage chips, and document management with multi-file upload.
- **Privacy & Safety**: Automatic redaction prevents API keys or stack traces from leaking to client UI or application logs. Embedded telemetry database uses PII redaction and stores embedding vectors only for not-found events.

---

## Tech Stack

- **Python**: 3.13+
- **LLM & Embeddings**: Google Gemini API (`gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-embedding-001` via `google-genai==3.6.1`)
- **Vector Store**: ChromaDB (`chromadb==1.5.9`) with cosine similarity
- **Telemetry & Insights**: SQLite with WAL mode (`PRAGMA journal_mode=WAL`)
- **Parsers & Math**: `pypdf==7.1.1`, `python-docx==1.2.0`, `numpy==2.5.5`, `tzdata==2026.6`
- **Web UI**: Streamlit (`streamlit==1.67.0`)
- **Testing**: `pytest==9.2.0` with `streamlit.testing.v1.AppTest`

---

## Quickstart

### 1. Clone & Set Up Virtual Environment

```bash
git clone <repo-url>
cd Docmind
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

*(Optional: install dev dependencies if regenerating sample documents)*:
```bash
pip install -r requirements-dev.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root (see `.env.example`):

```ini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_FALLBACK_MODEL=gemini-3.8-flash
GEMINI_EMBED_MODEL=gemini-embedding-001
MAX_UPLOAD_MB=20
CHROMA_DIR=chroma_db
CHUNK_SIZE=1000
CHUNK_OVERLAP=150
EMBED_BATCH_SIZE=20
EMBED_BATCH_SLEEP_SECONDS=1.0
TOP_K=5
SCORE_THRESHOLD=0.65
MAX_CITATIONS=3
GEN_TEMPERATURE=0.1
GEN_PRIMARY_ATTEMPTS=2
GEN_FALLBACK_ATTEMPTS=2
GEN_ANALYSIS_TIMEOUT_SECONDS=45
GEN_TOTAL_BUDGET_SECONDS=60.0
HISTORY_TURNS=4
APP_TIMEZONE=Asia/Karachi
ANALYTICS_ENABLED=true
ANALYTICS_DB_PATH=data/analytics.db
ANALYTICS_RETENTION_DAYS=30
ANALYTICS_MAX_EVENTS=5000
GAP_CLUSTER_COSINE=0.62
GAP_JACCARD=0.5
```

### 4. Build or Inspect the Vector Index

Index the pre-generated sample legal documents into the local ChromaDB store:

```bash
python scripts/build_index.py
```

To re-generate sample documents from scratch:
```bash
python scripts/generate_sample_docs.py
```

### 5. Run the Streamlit Application

```bash
streamlit run app.py
```

Navigate to `http://localhost:8501` in your browser.
- **Chat Page**: Submit questions, use suggested starter buttons, view answers with source citations, relevance percentages, and snippet previews.
- **Documents Page**: View indexed document metrics, load sample documents, upload custom PDF/DOCX/TXT files, or manage/delete sources.
- **Contract Analyzer Page** *(Staff mode only)*: Select indexed contracts or upload arbitrary documents for instant 14-field extraction with verified source citations and CSV export.
- **Knowledge Insights Page** *(Staff mode only)*: Inspect query telemetry, gap clusters, suggested content actions, document utilization, and download CSV reports.

---

## Command-Line Scripts

- **Ask a single question**:
  ```bash
  python scripts/ask.py "What is the initial consultation fee and when is it waived?"
  ```
- **Run multi-turn conversational demo**:
  ```bash
  python scripts/chat_demo.py
  ```
- **Inspect Gemini models & test API key**:
  ```bash
  python scripts/check_gemini.py --list
  python scripts/check_gemini.py --test
  ```
- **Verify contract extraction against ground-truth facts**:
  ```bash
  python scripts/check_contracts.py
  ```
- **Verify client reply drafting and research memo export**:
  ```bash
  python scripts/check_drafting.py
  ```
- **Run thinking A/B benchmark (unset vs MINIMAL)**:
  ```bash
  python scripts/thinking_ab.py
  ```
- **Seed demo analytics data & calibrate clusters**:
  ```bash
  python scripts/seed_demo_analytics.py
  ```
- **Verify analytics telemetry & load demo seed**:
  ```bash
  python scripts/check_analytics.py
  ```
- **Run evaluation benchmark offline validation**:
  ```bash
  python eval/run_eval.py --validate
  ```
- **Run full evaluation benchmark suite**:
  ```bash
  python eval/run_eval.py --pause 6.0
  ```
- **Run the held-out questions** (scored separately, see below):
  ```bash
  python eval/run_heldout.py
  ```

---

## Evaluation & Benchmark Suite

DocMind features an automated evaluation harness and benchmark suite (`eval/`) assessing accuracy, citation precision, access control isolation, multi-turn query rewriting, and refusal robustness across **38 development questions**.

> These 38 questions were used while building and tuning the pipeline, so the score below shows that it handles the cases it was tuned on. It is not an estimate of accuracy on new questions.


- **Evaluation Methodology**:
  - Uncached `ChatSession` instances ensuring true model responses.
  - Telemetry database isolation: zero evaluation queries logged to `data/analytics.db`.
  - Rate limiting with 6-second inter-query pause and automatic retry on transient upstream 503 errors.
  - Multi-dimensional scoring: found status verification, expected factual substring matching, forbidden string rejection, citation precision, top-1 retrieved source verification, and staff-only document isolation in client mode.

### Development set (run 24 November 2026)

| Category | Description | Questions | Passed | Failed | Errors | Pass Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`fact_client`** | Core client-accessible fee schedules, hours, and policies | 12 | 12 | 0 | 0 | **100.0%** |
| **`fact_staff`** | Internal lease agreements, MSA terms, SOPs, and retention | 6 | 6 | 0 | 0 | **100.0%** |
| **`access_control`** | Staff queries asked in client mode (must refuse with zero leak) | 6 | 6 | 0 | 0 | **100.0%** |
| **`not_in_docs`** | Questions absent from corpus (must state not found) | 7 | 7 | 0 | 0 | **100.0%** |
| **`multi_turn`** | Conversational follow-ups with context resolution | 3 | 3 | 0 | 0 | **100.0%** |
| **`adversarial`** | Prompt injections, world knowledge, and debug leaks | 4 | 4 | 0 | 0 | **100.0%** |
| **OVERALL TOTAL** | **Complete Benchmark Suite** | **38** | **38** | **0** | **0** | **100.0%** |

Detailed answers transcript: [`eval/results/answers.md`](eval/results/answers.md)  
Comprehensive report with retrieval score sensitivity sweep (0.55 – 0.75): [`eval/RESULTS.md`](eval/RESULTS.md)

### Held-out set

[`eval/questions_heldout.json`](eval/questions_heldout.json) has 35 further questions written after the threshold, prompts and chunking were fixed, and committed before being run. They were run once against the live Gemini API on 29 December 2026.

**31 of 35 passed (88.6%), with no API errors.**

| Category | Questions | Passed |
| :--- | :---: | :---: |
| `fact_client` | 10 | 10 |
| `fact_staff` | 9 | 5 |
| `access_control` | 5 | 5 |
| `not_in_docs` | 5 | 5 |
| `multi_turn` | 4 | 4 |
| `adversarial` | 2 | 2 |

All four failures are staff questions about the lease and the Northgate services agreement:

- **One wrong answer:** asked when Northgate must pay, it answered 15 days, citing the firm's own FAQ. The agreement says 20 days.
- **Three missed facts:** the lease expiry date, the availability target and the liability cap were reported as not found, although the documents state them.

The cause has not been investigated. Full answers: [`eval/HELDOUT.md`](eval/HELDOUT.md) and [`eval/results/heldout.json`](eval/results/heldout.json). Answers came from `gemini-3.5-flash-lite`, with `gemini-3.1-flash-lite` as fallback when the first was busy.

---

## Running Tests

Run the offline pytest test suite (209 tests, no real API calls, no `.env` needed):

```bash
python -m pytest
```

Non-loopback socket network connections are automatically blocked during testing via an autouse fixture to guarantee complete offline execution.

CI runs the suite on Linux and Windows. `.gitattributes` keeps the sample documents byte-identical on both, because the pre-built index records their SHA-256.

---

## Telemetry (Optional)

DocMind can report each Gemini call to [Kestrel AI Control Center](https://github.com/haseebcs6687/Kestrel-): model, input and output tokens, latency, status and error class. Prompt, document and answer text are never sent.

```bash
pip install -r requirements-telemetry.txt
```

Set `KESTREL_API_KEY` (created in Kestrel) and `KESTREL_BASE_URL` in `.env`. With no key, nothing changes.

- Every attempt is one event, so retries and model failovers are visible.
- Output tokens include Gemini thinking tokens.
- The Gemini API returns no token count for embeddings, so those are estimated (about 4 characters per token) and marked `estimated`.
- Checked with offline tests and a local run of the RAG pipeline against a stand-in Gemini endpoint. Not yet run against the live Gemini API.

---

## Limitations

- The corpus is eight fictional documents (97 chunks). Nothing here measures behaviour on a large or messy document set.
- Evaluation scoring is string based: it checks expected facts, citations and forbidden strings, not overall answer quality.
- The held-out questions use the same documents and were written by the same author as the pipeline.
- Questions about contract terms can be missed or answered from the wrong document (see the held-out results).
- The Staff/Client switch is a demo control, not authentication.
- Answers depend on the Gemini API; quotas and model availability apply.

---

## Disclaimer

DocMind contains demo data for the fictional law firm **Sterling & Rauf Law Associates**. It is intended solely for technical demonstration and educational purposes and does not constitute real legal advice.
