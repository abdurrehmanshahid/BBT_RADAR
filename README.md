# BBT Radar

BBT Radar is a local, single-user technology intelligence dashboard for Big Binary Tech. It monitors a curated set of public RSS/Atom sources and surfaces material that BBT can build, sell, teach, or act upon. It uses deterministic rules—not paid AI APIs—to reject general news, consumer gadgets, shopping, celebrity content, and other noise.

## Quick start

Requirements: Git and Python 3.12 or newer.

### Windows 10/11

```powershell
git clone <repository-url>
cd bbt-radar
setup.bat
run.bat
```

Open <http://127.0.0.1:8000>. Source administration is at <http://127.0.0.1:8000/admin/sources> and health is at <http://127.0.0.1:8000/health>.

### macOS or Linux

```bash
git clone <repository-url>
cd bbt-radar
chmod +x setup.sh run.sh run_ingestion.sh
./setup.sh
./run.sh
```

### Manual Windows setup

```powershell
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
python -m app.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run one ingestion pass with `run_ingestion.bat`, `./run_ingestion.sh`, or `python -m app.services.ingestion_pipeline`. The internal scheduler runs only while the server runs. Do not configure an external ingestion schedule while `SCHEDULER_ENABLED=true`.

## Morning and browser modes

The home page is the Morning Brief. It tracks review time only when **Mark brief reviewed** is pressed.

The brief can surface up to roughly 50 daily signals across its compact sections. Every page includes global search plus common clickable hashtags such as `#AIAgents`, `#AgenticAI`, `#MCP`, `#Automation`, and `#Cybersecurity`. Article cards also derive topic hashtags from their matched evidence; clicking one searches matching material across every source.

For Chrome startup, open Settings → On startup → Open a specific page, and add `http://127.0.0.1:8000`. The same instructions are available at `/setup/browser`.

For new tabs, open `chrome://extensions`, enable Developer mode, click **Load unpacked**, and select `browser-extension/`. The Manifest V3 extension requests no broad permissions, loads no remote scripts, and shows an offline page if the local server is unavailable.

## Background startup

On Windows, deliberately run `install_startup_task.bat` to create the per-user `BBT Radar` logon task. It uses an interactive, limited-privilege principal, launches `run_hidden.vbs`, restarts after failures, and writes to `logs/server.log`; setup never installs it automatically. Remove it with `remove_startup_task.bat`. Some organization-managed Windows installations deny standard users permission to register any task. If the installer reports access denied, right-click it and choose **Run as administrator** once; the resulting task still runs as your normal user with limited privileges. If creating the task manually, use an At log on trigger, run only while the user is logged on, launch this clone's `run_hidden.vbs`, set this repository as “Start in,” and enable restart on failure.

For macOS, create a user LaunchAgent whose `ProgramArguments` invokes the absolute path to `run.sh`. For Linux, create a user systemd unit with `ExecStart=/absolute/path/to/bbt-radar/run.sh`, then use `systemctl --user enable --now bbt-radar`. These examples require replacing the path and are not installed automatically.

## Configuration and security

Configuration lives in local `.env`; setup copies `.env.example` only when needed. SQLite data and fetched content stay under untracked `data/`. The server binds to `127.0.0.1` and source URLs are checked against local/private addresses to reduce SSRF risk.

Trusted LAN mode can be started with `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`. The MVP has no authentication: use this only on a trusted private network, never expose it directly to the public internet, and use a strong local `CSRF_SECRET`.

## Source behavior

The committed catalogue is seeded idempotently. Enabled candidates still depend on runtime availability and publisher policies. Feed-only sources are never asked for article bodies. Article fetches respect robots rules, use a descriptive user agent and domain delay, and never bypass login, paywalls, CAPTCHA, or technical controls. Disable any questionable source immediately from the admin page.

The high-credibility AI engineering set includes first-party feeds from HackerRank, Hugging Face, Google Developers, Microsoft Agent Framework, AWS Machine Learning, NVIDIA, OpenAI, GitHub, Cloudflare, and Kubernetes. OpenAI is consumed only as public RSS; no paid model or API is used.

Export/import portable metadata without full article bodies:

```powershell
python -m app.portability export-sources sources.json
python -m app.portability import-sources sources.json
python -m app.portability export-saved saved.json
```

## Development and updates

## Optional local TensorFlow summaries

Run `setup_tensorflow_summarizer.bat` once to create the Python 3.12 TensorFlow
environment and cache T5 locally. No AI API, account, or per-summary network call is
used. `run.bat` and `run_ingestion.bat` automatically prefer this environment when
it exists. The first summary after startup can take longer while TensorFlow loads.

Regenerate stored summaries from extracted article bodies:

```powershell
.\.venv-tf\Scripts\python.exe -m app.resummarize --article-id 15
.\.venv-tf\Scripts\python.exe -m app.resummarize --limit 50
```

```powershell
pytest
ruff check .
python -m app.seed
python -m app.services.ingestion_pipeline
```

After `git pull`, rerun `setup.bat` or `./setup.sh`; setup and seeding are safe to repeat.

While BBT Radar is running, enabled sources are checked automatically on the
scheduler. It also starts a due-source catch-up when the server launches and after
a browser page refresh, without delaying the rendered page. Refreshing does not
re-download a source before its configured crawl interval has elapsed.

## Known limitations

- BBT Radar monitors a curated registry; it does not scrape the entire internet.
- RSS coverage and formats depend on each publisher and can change.
- JavaScript-only pages may not be extractable.
- No paid AI model is used; summaries can use the optional local TensorFlow model,
  while explanations remain deterministic and evidence-based.
- Classification uses editable rules and will need tuning from feedback.
- It runs only while the local process and computer are running.
- The local MVP has no user authentication.
- Articles remain attributed and linked to their original publishers; full article text is never shown.
- Live feed validation requires internet access and should be repeated after source-policy changes.

## Future roadmap

Optional Ollama summaries, semantic search, user accounts, weekly digests, richer market/RFP connectors, article clustering, multilingual rules, PostgreSQL, and authenticated deployment are intentionally deferred until the local MVP is proven.
