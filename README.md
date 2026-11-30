# AccessAble AI — Advanced Website Accessibility Auditor

AccessAble AI combines browser-based axe-core checks, additional DOM checks, conservative WCAG mapping, Gemini explanations and suggested code fixes, per-account scan history, scan comparison, and downloadable PDF reports.

## Requirements

- Python 3.11 or newer (the project has also been developed with Python 3.14)
- Node.js and npm
- A Gemini API key for AI explanation and code-fix features
- Chromium installed through Playwright

## One-time setup (run from the project root)

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for this terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
.\venv\Scripts\Activate.ps1
```

### 2. Install Python dependencies and Chromium

```powershell
python -m pip install -r backend/requirements.txt
python -m playwright install chromium
```

### 3. Install axe-core

```powershell
npm install
```

### 4. Configure local environment

Create a `.env` file in the project root (do not share it or commit it):

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
ACCESSABLE_SECRET_KEY=YOUR_LONG_RANDOM_SESSION_SECRET
```

The application does not need `.env` to be included in a project ZIP. Keep your existing local `.env` file when updating the project.

## Run the application

Open two PowerShell terminals.

**Terminal 1 — backend (from project root):**

```powershell
python backend/app.py
```

Backend health check: `http://127.0.0.1:5000/api/health`

**Terminal 2 — frontend:**

```powershell
cd frontend
python -m http.server 5501
```

Open: `http://127.0.0.1:5501/index.html`

Use the same host consistently (`127.0.0.1` for both frontend and backend) so the session cookie works as expected.

## Main capabilities

1. Playwright browser scan with axe-core.
2. Additional checks for labels, language, image alternative text, landmarks, title, button/link names, and heading sequence.
3. WCAG references based on known rule mappings or axe-core tags; uncertain mappings are marked for review.
4. Gemini-generated explanations and structured suggested HTML fixes.
5. Before/after code review panels when actual source markup and a suggested replacement are available.
6. Per-account scan history and latest-versus-previous comparison.
7. PDF report containing scan metrics, findings, WCAG mapping confidence, and AI output when generated.

## Important interpretation and limitations

- The accessibility score is a project-specific heuristic estimate. It is not an official WCAG score or certification.
- Automated scans cannot replace manual keyboard, screen-reader, zoom/reflow, and user testing.
- AI code is a suggestion only. AccessAble AI does not modify the scanned live website; developers must review, apply, and retest suggestions.
- A WCAG mapping marked `requires_review` must not be treated as a verified criterion.
- The scanner is intended for public websites that you are authorized to test. Local/private network destinations are blocked.
- Gemini features require a valid API key and may be affected by provider quota or availability. Scanning, history, comparison, and PDF generation do not depend on Gemini.

## Database migration

On startup, the application adds a nullable `user_id` column and indexes to an existing `scan_history` table if needed. Existing users and historical rows are preserved. Old rows that predate account ownership remain unassigned and are not shown in a signed-in user's history.

## Tests

After installing dependencies, run:

```powershell
python -m unittest discover -s tests -v
```

The tests cover core mapping, scoring, database migration/isolation, URL validation, and PDF generation. A full live scan and Gemini test still require network access and a configured API key.

### Updating an existing installation safely

The update ZIP intentionally does **not** include `.env` or `database/accessable.db`. Extract it over your existing `AccessAble_AI` folder and keep both local files untouched. The startup migration adds the account ownership column without deleting existing records. Old scans that were saved before account ownership was introduced stay unassigned; new scans are stored under the signed-in account.
