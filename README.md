# PrepTrack. — FAANG-targeted SDE Interview Preparation Planner

A local web app that plans, tracks and adapts a 26-week (six-month) software-engineering
interview preparation plan. It runs on your computer and costs nothing: open-source
libraries, a local SQLite database, no accounts and no cloud. PrepTrack AI runs on local
Ollama by default; adding your own API key is optional.

- **Backend:** Django 5.2 LTS + Django REST Framework, SQLite, served by Waitress
- **Frontend:** React 19 + TypeScript + Vite, Tailwind CSS v4, Recharts, Framer Motion
- **Network:** listens on `127.0.0.1` only, so other devices on your Wi-Fi can't reach it

## Start it

Requirements: Python 3.10+ and Node.js 20+.

**macOS / Linux**

```bash
cd preptrack
./start.sh
```

**Windows** (PowerShell or Command Prompt)

```powershell
cd preptrack
.\start.cmd
```

You can also double-click `start.cmd` in File Explorer. When installing Python, tick
"Add python.exe to PATH". The Windows script detects your time zone automatically; if it
can't, set it once with `setx PREPTRACK_TIMEZONE Asia/Kolkata` and open a new terminal.

The first run installs packages and downloads the FAANG company-tagged question dataset
(a minute or two, needs internet). Later runs start in seconds and work offline; the
dataset refreshes itself once a month when you're online. The script builds the UI,
prepares the database, loads demo data if the database is empty, and opens
<http://127.0.0.1:8000>. Press `Ctrl+C` to stop. Use another port with `PORT=8080 ./start.sh` (Windows PowerShell: `$env:PORT=8080; .\start.cmd`).

### Your own plan

The first launch shows **demo data**. When you're ready, open **Settings → Start fresh from
today**. That erases the demo data and lays out your 26-week plan starting today.

## Features

| Page | What it does |
| --- | --- |
| **Dashboard** | Overall completion, today's study time against your budget, completed/pending/missed counts, weekly and 8-week charts, progress by track, focus areas and insights |
| **Daily Planner** | Each day's tasks with checkboxes and a GeeksforGeeks reading link per topic, the **daily FAANG assignment** (previously asked and highly expected questions for the day's topics), an **optional Java & Spring Boot** lesson, *Study more today*, *Lighter day*, move/postpone/skip and your own tasks |
| **6-Month Roadmap** | Months → weeks → topics across DSA, CS fundamentals, Python & Django, LLD/HLD, AI and interview prep. Every track filter shows only the weeks and months that contain that track, with its own progress; Java & Spring Boot appears as an optional track |
| **Smart Schedule** | Deadline health, 3-week load chart, rescheduled/postponed/overflow lists and a rescheduling log |
| **Progress Tracker** | Weekly and monthly performance, effort ranking, track radar, heatmap, burndown, weekday consistency, topic table |
| **Weekly Assessments** | Two assignments per week: **Type 1**, a concept quiz from the topics you covered (weak topics get revision tasks), and **Type 2**, an interview set of previously asked and highly expected FAANG questions for the week's topics |
| **Interview Questions** | The question bank: sort **company-wise** (Amazon, Apple, Google, Meta, Netflix), **topic-wise**, by **expected score** or difficulty; filter by topic, category, difficulty, solved state, source and free problems; tick questions as solved and keep solution notes |
| **PrepTrack AI** | A movable round tutor button: ask doubts with worked examples, find extended free links, and choose how it answers (below) |

### Python & Django, with Java optional

Python & Django is the required language track. The original Java & Spring Boot day-wise
lessons are kept as optional recommendations: the planner suggests one each day and the
roadmap lists them, but they never count toward your daily budget, progress or schedule.

### Interview question bank

- **Interview reports (54):** curated questions from published FAANG candidate reports and
  company-tagged practice pages (GeeksforGeeks, Hello Interview, DataLemur). Each links to
  its source and makes no frequency claim. Covers DSA, CS fundamentals, SQL, Python/Django,
  system design, AI and behavioral rounds.
- **Company-tagged problems (about 2,800):** downloaded from the public community dataset
  [liquidslr/leetcode-company-wise-problems](https://github.com/liquidslr/leetcode-company-wise-problems)
  by `manage.py import_question_dataset`. The repository has no license file, so PrepTrack
  never bundles it: each computer downloads it for personal study into `backend/.dataset/`
  (git-ignored). LeetCode's public problem list is used to mark paid-only problems.
- **Expected score (0–100):** a recency-weighted frequency per company. Appearances in the
  last 30 days count ×4, 3 months ×3, 6 months ×2 and all time ×1, divided by 10.
- Daily and weekly picks are deterministic. Ticking a question never reshuffles them.

```bash
backend/.venv/bin/python backend/manage.py import_question_dataset            # download / refresh now
backend/.venv/bin/python backend/manage.py import_question_dataset --if-missing
```

### PrepTrack AI: two modes

Open the AI button → **Settings** and pick one:

1. **Local (Ollama)** — free, private and offline. Install [Ollama](https://ollama.com/download),
   then run `ollama pull qwen2.5:3b` (or any installed chat model; pick it in Settings).
   PrepTrack only talks to Ollama at `127.0.0.1:11434` and refuses cloud models.
2. **Your API key** — Google Gemini, Groq or OpenRouter (all have free tiers), OpenAI or
   Anthropic Claude. Paste a key, save, and *Test connection* checks it and picks a current
   model (or type a model ID yourself).

How keys are handled:

- The key is saved only in `backend/.ai_settings.json` with owner-only permissions
  (git-ignored) and is never sent back to the browser; the UI shows its last four characters.
  You can remove it any time. Alternatively set `PREPTRACK_AI_API_KEY` and
  `PREPTRACK_AI_PROVIDER` (`gemini`, `groq`, `openrouter`, `openai` or `anthropic`).
- The server sends a saved key only to that provider's fixed HTTPS endpoint, with
  certificate verification. Each question sends your question, the last few chat turns and
  matching roadmap topic summaries; your plan, progress and notes are never sent.

## How the smart scheduler works

1. **Daily limit.** No day is planned above your limit (180 minutes by default, adjustable
   from 60 to 180 in Settings).
2. **Only you can go over it, and only for today.** *Study more today* adds 30–120 minutes to
   today. Overdue work fills that time first, then your next tasks are pulled forward.
3. **Missed tasks reschedule themselves** into the next free slots, most important first.
4. **The deadline never moves.** Work that can't fit is flagged instead, and comes back when
   there is room again.

Daily assignments, weekly interview sets and optional Java lessons are extra practice:
they never change the budget or the schedule.

## Your data

- Plan and progress: `backend/db.sqlite3`. Copy that file to back up.
- AI settings and an optional API key: `backend/.ai_settings.json`.
- Downloaded question dataset: `backend/.dataset/company_questions.json`.
- `backend/.secret_key` is Django's signing key, generated on first run. Keep it private.

## Security

The app has no login because it's single-user and bound to `127.0.0.1`. Every write
request must pass Django's CSRF check and send JSON, unknown `Host` headers are rejected
(DNS-rebinding protection), and pages are served with a strict Content-Security-Policy.
Don't change the bind address to `0.0.0.0` or expose the port: anyone who could reach it
could read and change your plan and use your saved AI key.

## Development

```bash
./dev.sh     # macOS / Linux: Django API on 127.0.0.1:8000 + Vite hot reload on http://127.0.0.1:5173
.\dev.cmd    # Windows (run .\start.cmd once first)
```

## Tests

```bash
cd backend && .venv/bin/python manage.py test planner   # 66 backend tests (no network, no model, no API key)
PREPTRACK_BROWSER_TESTS=1 .venv/bin/python manage.py test planner.tests.test_tutor_browser   # tutor in Chrome
cd .. && ./e2e/run-e2e.sh                                # 23-step browser test in your Chrome
backend/.venv/bin/python e2e/check_leetcode.py           # verifies curriculum LeetCode links are free
./e2e/check-links.sh                                     # HTTP status of every other link
```

Tests use throwaway databases, temporary AI settings and a small synthetic question set
(`e2e/fixtures/`), so your real data, key and dataset are never touched. Browser tests drive
your installed Google Chrome and save screenshots to `frontend/e2e/screenshots/`.

## Project layout

```
preptrack/
├── start.sh / dev.sh                 one-command local start / dev mode (macOS, Linux)
├── start.cmd / dev.cmd (+ .ps1)      the same for Windows
├── backend/
│   ├── preptrack/settings.py         loopback-only, CSRF-enforced, SQLite (WAL)
│   └── planner/
│       ├── data/                     curriculum, Python track, GFG readings, quiz and interview banks
│       ├── services/scheduler.py     daily limits, missed-task rescheduling, pull-forward
│       ├── services/question_catalog.py  question bank, expected scores, daily/weekly picks
│       ├── services/practice.py      daily assignments, weekly interview sets, optional Java
│       ├── services/tutor.py         PrepTrack AI (Ollama or API key), ai_config.py settings
│       ├── management/commands/      seed_demo, import_question_dataset
│       └── tests/                    backend test suite
├── frontend/src/                     React app (pages, components, charts)
└── e2e/                              browser test runner, fixtures and link checkers
```
