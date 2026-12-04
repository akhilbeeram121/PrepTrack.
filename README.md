# PrepTrack. — FAANG-targeted SDE Interview Preparation Planner

A web app that plans, tracks and adapts a 26-week (six-month) software-engineering
interview preparation plan, for the **Python full stack** or the **Java full stack**.
It runs on your computer for free (local mode), or for many learners with sign-in and a
Postgres database (multi-user mode). PrepTrack AI answers through
[FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) (free, one unified key) or your
own provider key.

- **Backend:** Django 5.2 LTS + Django REST Framework, SQLite or Postgres, served by Waitress
- **Frontend:** React 19 + TypeScript + Vite, Tailwind CSS v4, Recharts, Framer Motion
- **Network:** local mode listens on `127.0.0.1` only, so other devices on your Wi-Fi can't reach it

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
(a minute or two, needs internet). Later runs start in seconds; the dataset refreshes itself
once a month when you're online. The script builds the UI, prepares the database and opens
<http://127.0.0.1:8000>. Press `Ctrl+C` to stop. Use another port with `PORT=8080 ./start.sh`
(Windows PowerShell: `$env:PORT=8080; .\start.cmd`).

### Start your journey: Python or Java

The first screen asks for your **full-stack track**:

- **Python full stack:** Python internals, collections, concurrency and async, then Django
  (ORM, REST, auth, testing, a full project). Java & Spring Boot is your optional track.
- **Java full stack:** core Java, collections, streams, concurrency and the JVM, then Spring
  Boot (REST, Spring Data JPA, security, testing, a full project). Python & Django is your
  optional track.

Both tracks share DSA, CS fundamentals, LLD/HLD, AI and interview prep, with the same daily
rhythm. The track is fixed while a plan runs; to switch, use **Settings → Start fresh** and
pick the other track (this starts a new plan from today). *Explore with demo data* loads
three weeks of realistic history instead.

## Features

| Page | What it does |
| --- | --- |
| **Dashboard** | A **streak calendar** on top (one emoji per day: 🔥 every planned task done, 👍 at least one, 😢 nothing; browse earlier months), overall completion, today's study time against your budget, completed/pending/missed counts, weekly and 8-week charts, progress by track, focus areas and insights |
| **Daily Planner** | Each day's tasks with checkboxes, showing only the main tag (DSA, Java, CS…) and a red/yellow/green **criticality dot**; rest the pointer on a task (or tap its 📎 chip) for its GeeksforGeeks reading, **2–3 YouTube video lessons** per topic (Striver and Abdul Bari for DSA) and practice links. Also the **daily FAANG assignment**, the **optional track** (that day's lessons plus its own daily assignment), *Study more today*, *Lighter day*, move/postpone/skip and your own tasks |
| **Next contest** (sidebar) | The next LeetCode (weekly/biweekly), CodeChef (Starters) or Codeforces contest, with a platform toggle and a link to the contest page. Light yellow on contest day, orange in the last two hours, red while it runs. Times are computed from the platforms' fixed weekly slots in the browser (no fetching); Codeforces has no fixed slot, so it links to the schedule |
| **6-Month Roadmap** | Months → weeks → topics for your track. Every track filter shows only the weeks that contain it; the optional track has its own filter and topic sheets |
| **Smart Schedule** | Deadline health, 3-week load chart, rescheduled/postponed/overflow lists and a rescheduling log |
| **Progress Tracker** | Weekly and monthly performance, effort ranking, track radar, heatmap, burndown, weekday consistency, topic table |
| **Weekly Assessments** | Per week: **Type 1**, a concept quiz from the topics you covered (weak topics get revision tasks), and **Type 2**, an interview set of previously asked and highly expected FAANG questions. The optional track has its own 6-question quiz and interview set |
| **Interview Questions** | The question bank: sort **company-wise** (Amazon, Apple, Google, Meta, Netflix), **topic-wise**, by **expected score** or difficulty; filter by topic, category, difficulty, solved state, source and free problems; tick questions as solved and keep solution notes |
| **PrepTrack AI** | A movable tutor button: ask doubts with worked examples and find extended free links. The chat window resizes from its corner (drag, arrow keys, double-click to reset) and can be maximized |
| **Settings** | Name, daily limit, deadline, your locked track, Start fresh (with track choice), feedback and, when signed in, your account: sign out, change password, change security question. **PrepTrack Pro** plans appear here only once the Pro switch is on (see below) |

### The optional track

Optional lessons work like your other tasks: open their details, keep notes, and tick them
off on **any day**. They never move, never count toward your daily budget or progress, and
can't be skipped or rescheduled. The optional weekly quiz can be taken and retaken like the
main one; weak topics get optional revision lessons, and your schedule never changes.

### Interview question bank

- **Interview reports (54):** curated questions from published FAANG candidate reports and
  company-tagged practice pages (GeeksforGeeks, Hello Interview, DataLemur). Each links to
  its source and makes no frequency claim.
- **Company-tagged problems (about 2,800):** downloaded from the public community dataset
  [liquidslr/leetcode-company-wise-problems](https://github.com/liquidslr/leetcode-company-wise-problems)
  by `manage.py import_question_dataset`. The repository has no license file, so PrepTrack
  never bundles it: each server downloads it into `backend/.dataset/` (git-ignored).
- **Expected score (0–100):** a recency-weighted frequency per company. Appearances in the
  last 30 days count ×4, 3 months ×3, 6 months ×2 and all time ×1, divided by 10.
- Questions are language-neutral, so Java learners see them under the matching Java topics.
  Daily and weekly picks are deterministic. Ticking a question never reshuffles them.

```bash
backend/.venv/bin/python backend/manage.py import_question_dataset            # download / refresh now
backend/.venv/bin/python backend/manage.py import_question_dataset --if-missing
```

### PrepTrack AI

Open the AI button → **Settings** and choose a provider:

1. **FreeLLMAPI (default, free).** A self-hosted, open-source router that combines the free
   tiers of many providers behind **one unified key**. Install it with its
   [official guide](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/install/01-install.md)
   (Docker one-liner or desktop app), add your provider keys in its dashboard, then paste the
   unified key (`freellmapi-…`) and its URL (default `http://localhost:3001/v1`) into
   PrepTrack. The **Model** list starts with **Auto modes**: `auto` (your fallback chain),
   `auto:smart`, `auto:fast`, `auto:reliable`, `auto:balanced`, `auto:cheap` and `fusion`;
   *Find models* adds the models your router can serve right now. Each answer shows which
   model FreeLLMAPI routed it to.
2. **A provider key:** Google Gemini, Groq or OpenRouter (free tiers), OpenAI or Anthropic
   Claude. *Test connection* checks the key and picks a current model.

How keys are handled:

- Keys are encrypted in the database (Fernet) and never sent back to the browser; the UI
  shows the last four characters. In local mode you can also set `PREPTRACK_AI_API_KEY` and
  `PREPTRACK_AI_PROVIDER`.
- Built-in providers are fixed HTTPS hosts with certificate verification. The FreeLLMAPI URL
  is checked before every call: PrepTrack connects only to the address it vetted, never
  follows redirects and refuses link-local/metadata addresses. In multi-user mode it only
  connects to public `https://` addresses (a hosted PrepTrack can't reach your laptop's
  `localhost`).
- Each question sends your question, the last few chat turns and matching roadmap topic
  summaries; your plan, progress and notes are never sent.

## How the smart scheduler works

1. **Daily limit.** No day is planned above your limit (180 minutes by default, adjustable
   from 60 to 180 in Settings).
2. **Only you can go over it, and only for today.** *Study more today* adds 30–120 minutes to
   today. Overdue work fills that time first, then your next tasks are pulled forward.
3. **Missed tasks reschedule themselves** into the next free slots, most important first.
4. **The deadline never moves.** Work that can't fit is flagged instead, and comes back when
   there is room again.

Daily assignments, weekly interview sets and the optional track are extra practice: they
never change the budget or the schedule.

## Multi-user mode (Supabase Auth + Postgres)

Set these environment variables (see [`.env.example`](.env.example)); without them
PrepTrack stays in local mode:

| Variable | Purpose |
| --- | --- |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Turns on sign-in (username + password) with Supabase Auth |
| `SUPABASE_SECRET_KEY` | Server-only; lets PrepTrack create accounts and reset passwords |
| `SUPABASE_JWT_SECRET` | Only for projects that still use the legacy HS256 secret; signing-key projects are verified through their JWKS |
| `DJANGO_SECRET_KEY` | Required in multi-user mode, the same on every server |
| `DATABASE_URL` | Postgres, e.g. Supabase's transaction pooler (`sslmode=require`) |
| `PREPTRACK_ALLOWED_HOSTS`, `PREPTRACK_TRUSTED_ORIGINS` | The public host name(s) and HTTPS origin(s) |
| `PREPTRACK_ENCRYPTION_KEY` | Optional Fernet key for saved AI keys |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Pro checkout; only used once the Pro switch in `settings.py` is on |

Every API request must carry a valid Supabase access token (signature, expiry, audience and
issuer are verified); each learner only ever reaches their own plan, tasks, quizzes, notes,
AI settings and payments. The browser never talks to Supabase directly: sign-in, token
refresh, sign-out and password changes go to `/api/auth/v1/…` on PrepTrack's own domain and
`planner/auth_proxy.py` relays them to Supabase Auth from the server (some Indian ISPs block
`supabase.co`, which otherwise shows up as "network error" on the sign-in page). The relay only
knows the four sign-in endpoints, forwards JSON only, always uses the server's public key and
is rate-limited per address; the browser's security policy allows no other origin. Run `manage.py migrate` against the new database once before
starting. `start.sh` / `start.cmd` load a `.env` in the project folder automatically.

### Accounts: username, password and a security question

Learners sign up with a **username and password** (no email yet) and pick a **security
question** of their own; the answer is stored as a salted hash. *Forgot password?* on the
sign-in page shows the question and sets a new password after a correct answer (five wrong
answers lock resets for 15 minutes; sign-up and recovery are rate-limited per IP). Signed-in
learners change their password or question from Settings → Account, which also has **Sign
out**. Supabase Auth stores each account as `<username>@users.preptrack.invalid`, a reserved
domain that can never receive mail, and direct sign-ups to Supabase are disabled so every
account goes through PrepTrack's form.

### PrepTrack Pro: one switch, currently off

**Pro is switched off.** Every learner gets the whole app free, for as long as the switch
stays off: no trial, no plans, no prices, no payment screens, no billing API, and nobody is
told that anything is or could be paid. The payment code is all still here, waiting behind one
line in `backend/preptrack/settings.py`:

```py
PREPTRACK_PAYMENTS: str | None = None
```

To launch Pro:

1. Add the three Razorpay keys in Render → your service → **Environment**
   (`RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`). Keys never go in git.
2. Set the switch to the launch date, e.g. `PREPTRACK_PAYMENTS = "2027-03-01"`, commit and
   push. Render redeploys.

From launch day every learner has a **7-day free trial** (the trial banner and the countdown
in Settings come back). Learners who signed up before the launch date get their 7 days counted
from the launch date, so nobody is locked out the day Pro goes live. After the trial, the
daily planner, smart schedule, progress tracker, weekly assessments, interview question bank
and PrepTrack AI answers need Pro; the dashboard, roadmap and Settings (where the plans are)
stay open. The lock only applies while the Razorpay keys are set: with the switch on but no
keys, the plans are shown but can't be bought and nothing is blocked. Setting the switch back
to `None` turns all of it off again; nothing else needs to change.

#### Granting Pro by hand

Pro is one row per learner in `planner_subscription` (`preptrack` schema):
`plan_code` (`monthly` or `yearly`) and `current_period_end` (Pro lasts until that time).
In the Supabase dashboard open **SQL Editor** and run, with the learner's username:

```sql
insert into preptrack.planner_subscription (user_id, plan_code, current_period_end, updated_at)
select a.user_id, 'yearly', now() + interval '365 days', now()
from preptrack.planner_account a where a.username = 'learner_username'
on conflict (user_id) do update
  set plan_code = excluded.plan_code, current_period_end = excluded.current_period_end, updated_at = now();
```

To end Pro early, set that row's `current_period_end` to a past time. **Table Editor →
schema `preptrack` → `learner_overview`** lists every learner with sign-up date, plan and
whether Pro is active; `planner_subscription` can be edited there too. (While the switch is
off a Pro row changes nothing: everyone already has everything.)

### Learner feedback

Settings → **Feedback** takes one short note (up to 50 characters) about anything that isn't
working and thanks the learner. Notes are stored in `planner_feedback` with the learner, the
page they were on and the time: read them in the Supabase **Table Editor → schema
`preptrack` → `planner_feedback`** (or Django admin) to decide what to fix next.

How the Supabase project is set up (Mumbai, `ap-south-1`):

- PrepTrack's tables live in a private `preptrack` schema owned by a dedicated
  `preptrack_app` login role (`search_path = preptrack`). Supabase's public Data API only
  exposes `public`, and its `anon`/`authenticated` roles have no access to that schema, so
  the public browser key can't read PrepTrack's tables.
- Database connections require TLS and are verified against Supabase's root CA, bundled in
  `backend/preptrack/certs/` (`sslmode=verify-full`).
- Sign-ups are confirmed automatically for now, because Supabase's built-in email only
  reaches project team members. Connect your own SMTP sender before relying on
  password-reset emails.
- The Free plan has no automatic backups. Take regular exports, or upgrade for daily backups.
- The values live in the git-ignored `.env` (owner-only). To run this computer against the
  Supabase database: `set -a; . ./.env; set +a; ./start.sh`.

### Paid plans (Razorpay, once the switch is on)

Settings shows **Monthly ₹77** (30 days) and **Yearly ₹399** (365 days). The server creates a
Razorpay order for the fixed price, Razorpay Checkout takes the payment, and the server
verifies Razorpay's signature before extending access (renewals add time after the current
end date). Point a Razorpay webhook at `/api/billing/webhook/` for the `order.paid` and
`payment.captured` events as a second, independent confirmation. Without keys the plans are
shown but checkout stays off. Payments are one-time per period and final: strict no-refund
policy, shown before checkout and in the Razorpay window. No GST invoices are issued. While
the switch is off, `/api/billing/…` answers 404 and the browser's security policy doesn't
allow Razorpay's scripts at all.

## Deploying (Render, free)

`render.yaml` describes PrepTrack as one free Render web service built from the `Dockerfile`
(Singapore region, health check on `/api/health/`, redeploys on every push to `main`). In the
Render Dashboard choose **New → Blueprint**, pick this repository and paste the secret values
it asks for (the same ones as in your private `.env`). Render sets `RENDER_EXTERNAL_HOSTNAME`,
which PrepTrack uses as its allowed host and HTTPS origin. Commercial use is allowed on the
free plan.

The image is built with the static files and the FAANG company-tagged question dataset
already in it, so a container start only runs the migrations and then serves: nothing is
downloaded while a learner waits. Every push to `main` rebuilds the image and refreshes the
dataset (in the Render Dashboard, **Manual Deploy → Clear build cache & deploy** does the
same without a commit); a running container also refreshes it in the background once the
copy is a month old.

### Keeping the free server awake

Free Render services sleep after about 15 idle minutes and take tens of seconds to wake, so
the first learner of the morning waits. A free uptime monitor keeps it awake:

1. Create a free account at [UptimeRobot](https://uptimerobot.com) and add an **HTTP(s)**
   monitor for `https://<your-render-host>/api/health/` with a 5-minute interval.
   `/api/health/` is public and unthrottled and runs `select 1` against the database, so each
   check also counts as activity for the Supabase project (free projects pause after a week
   without any).
2. Check the two allowances the ping relies on, which the providers may change: Render's free
   plan gives 750 instance-hours a month, enough for one service that never sleeps (31 days
   is 744 hours), and UptimeRobot's free plan allows 5-minute intervals.
3. The monitor's page doubles as an uptime history; a red check means the health endpoint
   could not reach the database.

**Measuring.** Compare **Supabase → Project → Usage → Egress** week over week (expect
several times less per active learner after this version), and time a page's API call from
your computer before and after a change:

```bash
curl -o /dev/null -s -w "%{time_total}s\n" -H "Authorization: Bearer <access token>" https://<your-render-host>/api/dashboard/
```

## Your data

- Local mode: plan and progress in `backend/db.sqlite3` (copy it to back up), the question
  dataset in `backend/.dataset/`, and Django's signing key in `backend/.secret_key` (keep it
  private; saved AI keys are encrypted with a key derived from it).
- Multi-user mode: everything lives in your Postgres database.

### Backups (free, nightly)

`.github/workflows/backup.yml` runs every night at 03:00 IST, dumps the private `preptrack`
schema with `pg_dump`, encrypts it (AES-256) and stores it as a GitHub Actions artifact for
90 days. One-time setup in the GitHub repository, **Settings → Secrets and variables → Actions**:

- `BACKUP_DATABASE_URL`: the session-pooler URL (same value as `MIGRATE_DATABASE_URL` in `.env`).
- `BACKUP_PASSPHRASE`: a long random string (`openssl rand -base64 32`). Keep it somewhere safe;
  dumps cannot be decrypted without it.

Run it once by hand from the **Actions** tab (*Nightly database backup → Run workflow*) to
confirm it is green. To restore, download the artifact and run:

```sh
gpg --decrypt preptrack-<stamp>.dump.gpg > preptrack.dump
pg_restore --dbname "$MIGRATE_DATABASE_URL" --schema=preptrack --clean --if-exists --no-owner preptrack.dump
```

The dump covers plans, progress, accounts, feedback and billing rows. Supabase Auth's own
user table (passwords) is not included because the app role cannot read it; if it is ever
lost, re-create each login from a Django shell and point the account at the new Supabase id:

```py
from planner.models import Account
from planner.services import supabase_admin
a = Account.objects.get(username="someone")
new_id = supabase_admin.create_user(a.username, "temporary-password-they-must-change")
a.user.username = new_id; a.user.save(update_fields=["username"])
```
- Upgrading from an older version keeps your plan and progress: it becomes the local
  learner's Python plan. `backend/.ai_settings.json` from older versions is no longer used
  and can be deleted.

### Housekeeping: task history

Task history (`planner_taskevent`) is what the Schedule page's log, the planner's "Missed on
this day" card and each task's History timeline read. The scheduler writes one row per miss
(with the day the task landed on), one per overflow or restore, and one per return of a
pulled task; tasks that merely shift because another task moved are only counted
(`reschedule_count`), not logged. The daily close deletes automatic rows older than 90 days
(`EVENT_RETENTION_DAYS` in `backend/planner/services/scheduler.py`); everything the learner
did (completed, reopened, skipped, their own moves, pulls, postpones, custom tasks) is kept
for good.

Older versions logged a row for every knock-on move and never pruned, so a database that ran
before this change can hold thousands of such rows per learner. Clean them up once, by hand,
from a computer with the `.env` secrets:

1. Trigger the **Nightly database backup** workflow in GitHub → Actions and wait for it to go
   green (the dump is your way back if anything looks wrong).
2. Dry run, through the session pooler: it only reports counts and deletes nothing.

   ```bash
   set -a; . ./.env; set +a
   DATABASE_URL="$MIGRATE_DATABASE_URL" backend/.venv/bin/python backend/manage.py prune_task_events --cascades
   ```

3. If the numbers look right, run the same command with `--yes`. It deletes in batches of
   5,000 rows (`--batch`); `--older-than DAYS` changes the window for automatic rows, and
   `--cascades` is what removes the legacy knock-on rows (any age). Learners' own actions are
   never deleted.

Postgres reuses the freed space for new rows straight away; the table size shown in the
Supabase dashboard only shrinks after a `VACUUM`, which Supabase runs on its own schedule.

## Security

Local mode has no login because it's single-user and bound to `127.0.0.1`; it refuses to
start if `PREPTRACK_ALLOWED_HOSTS` names any other host. Every write must pass Django's CSRF
check and send JSON, unknown `Host` headers are rejected (DNS-rebinding protection), and
pages are served with a strict Content-Security-Policy. Don't change the bind address to
`0.0.0.0` or expose the port in local mode: anyone who could reach it could read and change
your plan and use your saved AI key. To serve other people, use multi-user mode behind HTTPS.

## Development

```bash
./dev.sh     # macOS / Linux: Django API on 127.0.0.1:8000 + Vite hot reload on http://127.0.0.1:5173
.\dev.cmd    # Windows (run .\start.cmd once first)
```

## Tests

```bash
cd backend && .venv/bin/python manage.py test planner   # 132 backend tests (no network, no API key)
DATABASE_URL=postgresql://user@127.0.0.1:5432/db .venv/bin/python manage.py test planner   # same suite on Postgres
PREPTRACK_BROWSER_TESTS=1 .venv/bin/python manage.py test planner.tests.test_tutor_browser   # PrepTrack AI in Chrome
cd .. && ./e2e/run-e2e.sh                                # 26-step browser test in your Chrome
backend/.venv/bin/python e2e/check_leetcode.py           # verifies curriculum LeetCode links are free
./e2e/check-links.sh                                     # HTTP status of every other link
```

Tests use throwaway databases, a fake FreeLLMAPI router on `127.0.0.1` and a small synthetic
question set (`e2e/fixtures/`), so your real data, keys and dataset are never touched.
Browser tests drive your installed Google Chrome and save screenshots to
`frontend/e2e/screenshots/`.

Two guards keep the database bill down. `planner/tests/test_snapshots.py` pins every read
endpoint's JSON (committed under `planner/tests/snapshots/`, regenerate deliberately with
`PREPTRACK_UPDATE_SNAPSHOTS=1`), caps the SQL statements per endpoint and checks that heavy
columns (task notes and links, topic text, saved solutions) are fetched only for the rows a
page shows; `PREPTRACK_PRINT_QUERIES=1` prints statements and bytes returned per endpoint.
The browser test counts `/api/` requests per flow and fails when a page or action starts
fetching more than it needs.

## Project layout

```
preptrack/
├── start.sh / dev.sh                 one-command local start / dev mode (macOS, Linux)
├── start.cmd / dev.cmd (+ .ps1)      the same for Windows
├── .env.example                      every setting for multi-user mode, AI and payments
├── backend/
│   ├── preptrack/settings.py         local (loopback, CSRF) or multi-user (Supabase, Postgres) mode
│   └── planner/
│       ├── auth.py, tenancy.py       sign-in check and per-learner data scoping
│       ├── data/                     both stacks' curriculum, Java references, videos, quiz and interview banks
│       ├── services/scheduler.py     daily limits, missed-task rescheduling, pull-forward
│       ├── services/question_catalog.py  question bank, expected scores, daily/weekly picks
│       ├── services/practice.py      daily assignments, weekly interview sets, optional track
│       ├── services/tutor.py         PrepTrack AI (FreeLLMAPI or provider key), ai_config.py settings
│       ├── services/billing.py       Razorpay orders, signature checks and Pro access
│       ├── management/commands/      seed_demo, import_question_dataset
│       └── tests/                    backend test suite
├── frontend/src/                     React app (pages, components, charts)
└── e2e/                              browser test runner, fixtures and link checkers
```
