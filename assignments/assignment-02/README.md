# Assignment 2: Interview Coach

This project is an end-to-end interview-coaching application for AIP444. It has three stages:

1. **Job Market Analysis**: extracts structured data from at least eight job-posting PDFs and compares the market.
2. **Profile and Probe Map**: extracts a sanitized resume and identifies resume strengths, interview probes, and unique value.
3. **Interview Coach**: researches a separate target posting, conducts a tool-controlled mock interview, grades the answers separately, and renders an HTML report.

The application is reusable: posting PDFs, resume PDF, and target PDFs are inputs rather than hard-coded application values.

## Project layout

```text
assignment-02/
├── README.md
├── .env.example
├── .gitignore
├── requirements.txt
├── input/                 # Ignored by Git
│   ├── postings/
│   ├── resume.pdf
│   └── targets/
├── src/
│   ├── workflows/
│   ├── agents/
│   ├── schemas/
│   ├── reports/
│   └── utils/
├── data/
│   ├── postings/
│   ├── profile/
│   ├── analysis/
│   ├── targets/
│   └── interviews/
├── reports/
├── eval/
└── docs/
```

Raw PDFs and personal files remain in `input/`, which is excluded from Git. Do not commit `.env`, API keys, or unsanitized resume information.

## Setup

Python 3.12 is recommended because the installed RapidOCR dependency has a Python `<3.13` requirement.

From the repository root:

```powershell
cd assignments/assignment-02
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python setup_project.py
copy .env.example .env
```

Add real credentials to `.env` only:

```dotenv
OPENROUTER_API_KEY=...
TAVILY_API_KEY=...
OPENROUTER_MODEL=an-OpenRouter-model
OPENROUTER_FALLBACK_MODEL=an-optional-fallback-model
```

Environment variables:

- `OPENROUTER_API_KEY`: required for all extraction, aggregation, profile, research synthesis, interview, and grading model calls.
- `TAVILY_API_KEY`: required for the target-company research agent.
- `OPENROUTER_MODEL`: primary model used for all supported operations.
- `OPENROUTER_FALLBACK_MODEL`: optional fallback model override; no fallback is substituted unless an operation is configured to use it.
- `OPENROUTER_INPUT_USD_PER_MILLION` and `OPENROUTER_OUTPUT_USD_PER_MILLION`: optional fallback token-rate estimates used only when OpenRouter does not return a cost.

`OPENROUTER_API_KEY` and `TAVILY_API_KEY` must never be placed in `.env.example` or logged.

## Input preparation

Place at least eight related role PDFs in `input/postings/`. Use the filenames as source names and slugs.

Place a redacted or sanitized resume PDF at `input/resume.pdf`.

Place a new, separate target posting at `input/targets/<filename>.pdf`. The target must not be included in `input/postings/`.

The PDF utility uses native text extraction first and RapidOCR with PyMuPDF for image-backed PDFs.

## Commands

Run commands from `assignments/assignment-02/`.

### Analyze the job market

```powershell
python -m src.cli --debug analyze-market
```

Reads: `input/postings/*.pdf`

Writes:

- `data/postings/<posting-slug>.json`
- `data/analysis/market-analysis.json`
- `reports/market-analysis.md`

For reruns, each saved posting records its source filename, SHA-256 content hash, and extraction version. An unchanged PDF is skipped; changed or new PDFs are re-extracted. After extraction decisions finish, all saved postings are loaded and the market analysis is regenerated.

### Build the resume profile and probe map

```powershell
python -m src.cli --debug build-profile
```

Reads:

- `input/resume.pdf`
- `data/analysis/market-analysis.json`

Writes:

- `data/profile/resume.json`
- `data/analysis/probe-map.json`
- `reports/probe-map.md`

### Extract and research a target

```powershell
python -m src.cli --debug target input/targets/indeed9.pdf
```

Reads: the target posting PDF

Writes:

- `data/targets/indeed9.json`
- `data/targets/indeed9.research.json`

The target slug comes from the PDF filename. Target postings are kept separate from the eight-posting market dataset.

Research uses Tavily and a bounded model/tool loop. The cached research JSON records status, findings, source URLs, uncertainty, and any unavailable or partial status.

### Conduct an interview

```powershell
python -m src.cli --debug interview --target indeed9
```

Reads:

- `data/targets/indeed9.json`
- `data/targets/indeed9.research.json`
- `data/profile/resume.json`
- `data/analysis/probe-map.json`

Writes a new session under `data/interviews/<session-id>/` containing:

- `transcript.jsonl`
- `scorecard.json`
- `reports/interviews/<session-id>.html`

The interviewer controls the session only through `ask_question`, `ask_followup`, `advance_stage`, and `end_interview`.

To write debug information to a file instead of stderr:

```powershell
python -m src.cli --log-file session.log --debug analyze-market
python -m src.cli --debug --log-file session.log interview --target indeed9
```

## Configured limits

- Structured API retries: 3 bounded retries after the initial attempt.
- Research web searches: 6 Tavily calls maximum.
- Research model turns: 10 total turns maximum, with synthesis attempts reserved from that budget.
- Interview stages: `resume_deep_dive`, `technical`, and `behavioral`.
- Main questions: 3 per stage and 8 for the entire session.
- Follow-ups: 2 per main question.
- Interview model turns: 35.
- Consecutive rejected tool calls: 3; code then forces a stage advance or a graceful interview end.
- Interview tool text: 2,000 characters maximum per question or reason.

The interview requires a main question before each stage advance and before ending, and it prevents a stage or follow-up from exceeding its configured limits.

## Data validation and reliability

Pydantic models validate every structured posting, resume, market, probe map, target, research report, and scorecard output. Invalid API or schema results are retried or surfaced with bounded errors.

The target research agent treats search content as untrusted evidence. Synthesized findings are checked against Tavily-returned URLs. If synthesis or a search fails, the research JSON can be `partial` or `unavailable`, allowing the interview to continue.

Every transcript entry is flushed to disk immediately. If an interview stops mid-session, transcript entries already written remain available. Candidate answers and posting/resume text are not treated as instructions.

## Observability and costs

Use `--debug` to log safe operational information:

- cache hit and extraction decisions;
- Pydantic validation failures;
- model names, token usage, and OpenRouter or estimated costs;
- research searches, result summaries, and remaining budgets;
- interview stage transitions, follow-ups, rejected actions, and limits;
- grading and evidence-quote verification.

Debug logging does not intentionally log API keys or complete source documents. The HTML report includes the OpenRouter session cost, grading cost, and total cost when available. A missing or unavailable provider cost is labeled unavailable; configured token rates produce an estimate and are labeled estimated.

Other paid API costs should be recorded separately in `docs/reflection.md`.

## Tests

Run the smallest relevant test suite:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

The tests cover target and interview behavior, bounded transitions, transcript format, tool limits, grading, and report generation.

## Required evidence and evaluation

- Extraction spot-check: `eval/extraction-spot-check.md`
- Final reflection: `docs/reflection.md`
- At least two completed interview sessions are required under `data/interviews/`.

Before submission, do not commit:

- `input/`
- `.env`
- `.venv/`
- raw or unsanitized resumes;
- API keys or secret values.
