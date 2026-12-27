# Vanelle Academy

Vanelle Academy is the French-first language-learning application in `lucky-languages/`, with an Android wrapper and web edition.

## Start locally

Requirements: Python 3.12+ and pip.

```bash
cd lucky-languages
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. API documentation is at `http://127.0.0.1:8000/docs`. The web app is installable as a PWA in compatible browsers; its shell and public course responses can be cached, but authenticated features and messaging require the API to be reachable.

## Rich lesson experience

- Each lesson includes an automatically loaded, language-matched 3D teacher avatar. The avatar library and Google model-viewer are served from public CDNs, so the first load requires Internet; a clear message appears if the model cannot load.
- Learners can type an answer and check it, press **Compris** to save lesson completion, or press **Je n’ai pas compris** and identify the exact part that is unclear (explanation, example, exercise, vocabulary, or pronunciation).
- The language directory is a discovery catalogue, not a promise of completed courses. Procedural bulk lesson generation is no longer run at startup. Course drafts remain private until a designated administrator completes the human review workflow and publishes them. This deliberately prevents repeated template material from being presented as a finished curriculum.

## Docker — application + real local AI model

```bash
cp .env.example .env
# Edit .env: configure the SMTP provider, public HTTPS URL and first admin credentials.
docker compose up --build
```

On Windows PowerShell, use `Copy-Item .env.example .env`. Docker Compose reads `.env` automatically. Do not deploy with the example placeholders.

The first start pulls the Ollama runtime and downloads the actual `qwen2.5:1.5b` model weights into the persistent `lucky-models` volume. This requires an Internet connection for the first download and enough disk/RAM; later starts reuse the downloaded model. The app connects to that local model service and falls back to original exercises only if model generation fails. The model is provisioned automatically by the packaged Docker setup rather than committed as a huge binary in Git. SQLite is used for development and the compose example. The database is persisted in a named volume. For public multi-user production, migrate to PostgreSQL and configure HTTPS, backups, secret storage, monitoring, rate limits, and a proper deployment proxy before exposing it to the Internet.

## First administrator

Set these environment variables **before the first server start** to bootstrap the first administrator. No default admin credentials are created.

- `LUCKY_ADMIN_NAME`: display name
- `LUCKY_ADMIN_USERNAME`: username
- `LUCKY_ADMIN_PASSWORD`: unique password of at least 16 characters

PowerShell example:

```powershell
$env:LUCKY_ADMIN_NAME="Academy Admin"
$env:LUCKY_ADMIN_USERNAME="academy-admin"
$env:LUCKY_ADMIN_PASSWORD="replace-with-a-unique-long-secret"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If the administrator account already exists, changing these variables does not overwrite its password. Administrators can change roles through the administration panel.

## Full CEFR pathways and immersive environments

The application now seeds 198 original pathways in French, English and Spanish across A1–C2: 11 pathways per language and CEFR level, including 10 thematic specialisations at every level, with 999 distinct lessons in total. The thematic strands cover identity and intercultural exchange, community, sustainable cities, food systems, travel, health, science, entrepreneurship, digital citizenship, and arts and heritage. Each pathway combines reading comprehension, vocabulary and grammar, spoken interaction, written production, and mediation/project work, with level-specific objectives and original practice tasks. They are created as **private drafts**, not silently published. An academy administrator must review the language and pedagogy in Curriculum Studio before approving a course for learners. The seeder is idempotent and stores a scene association for each lesson.

The six interactive Three.js environments are a classroom, café, market, city street, hotel reception and railway station. Learners can rotate and zoom the 3D scene, tap highlighted vocabulary objects, follow a model dialogue and complete a situational mission. Authenticated learners can save mission completion to their account; the API exposes `GET /api/worlds/progress` and `POST /api/worlds/{scene_key}/progress`. Scenes are procedural 3D geometry rather than pre-rendered screenshots; Three.js and OrbitControls load from jsDelivr, so the first scene load needs Internet and a WebGL-capable browser. This is an interactive desktop/mobile-browser 3D experience, not a claim of VR headset support or 4K photorealistic assets.

Pedagogical alignment follows the Council of Europe's CEFR Companion Volume and action-oriented classroom guidance: learners use language to accomplish meaningful real-world tasks, with interaction and mediation included in the progression. The lesson texts are original app content, not copied from examination papers or textbooks. The framework is a reference for objectives and assessment design, not a certification or claim of official accreditation.

## Learning paths

- Vanelle Academy quiet-luxury visual system with ivory, champagne, sage and midnight-blue surfaces, responsive layouts, a reduced-motion-aware opening animation and CSS 3D accents.
- A CEFR-aware curriculum authoring workflow with draft courses, lesson authoring, review queue, human approval notes and publication gating. Only approved courses appear in the learner catalogue.
- Six interactive 3D situational learning environments (classroom, café, market, city, hotel, station), plus the 3D teacher gallery with six selectable avatars, camera controls and optional GLB import. Avatars and the viewer are loaded from external CDNs and require Internet.

## Modules implemented

- Registration/login with opaque bearer sessions, optional verified-email signup, expiring password recovery links, session revocation after password reset, legacy password-hash upgrades and persistent login throttling. Email-based flows require SMTP and APP_PUBLIC_URL configuration.
- Catalogue metadata for 200+ language identifiers; catalogue entries are not claims that full lessons are available
- An administrator-only course authoring and review workflow; no course is shown as available until it has passed human approval
- Lesson progress and saved difficulty history
- Local Ollama tutor. `docker compose up --build` starts an Ollama model service and downloads `qwen2.5:1.5b` into a persistent model volume on first launch; this initial download requires Internet and substantial disk/RAM. No cloud AI API is used by the tutor
- Timed multiple-choice exams for English, French and Spanish, server-side answer checking and scoring, 20-minute deadline and exit cancellation
- Classes, join codes, assignments, student submissions, teacher grading and gradebook integration
- Private/class messages, announcements, schedule, learning-resource uploads/downloads
- Weighted bulletin, PDF export, administrator overview and audit log
- Responsive PWA interface and limited offline shell/course cache
- GitHub Actions CI: Python compilation, JavaScript syntax check and API tests


## Account email configuration

Email verification and password recovery use SMTP. Configure these environment variables on the server; never commit real credentials:

- `SMTP_HOST`, `SMTP_PORT` (587 for STARTTLS or 465 with SSL)
- `SMTP_USERNAME`, `SMTP_PASSWORD`
- `MAIL_FROM`
- `APP_PUBLIC_URL` (public HTTPS base URL of the web app)
- `REQUIRE_EMAIL_VERIFICATION=true` to reject API registrations that omit an email address

Without a working SMTP provider and public URL, email registration and recovery return an explicit configuration error. No email is represented as delivered when the provider is unavailable. Tokens are single-use, stored as SHA-256 digests, and expire; password reset revokes all active sessions. Login attempts are throttled by account and remote address.

## Curriculum review and publication

An administrator creates a draft at `POST /api/admin/curriculum/courses`, adds lessons at `POST /api/admin/curriculum/courses/{id}/lessons`, checks the review queue at `GET /api/admin/curriculum/queue`, and records an explicit human decision at `POST /api/admin/curriculum/courses/{id}/review`. Approval requires sufficiently complete and distinct lesson content plus a review note. Only approved courses are visible through `GET /api/courses`; unreviewed lessons cannot receive learner progress. This automated gate checks structure and repetition, not linguistic truth: the named reviewer remains responsible for the actual language and pedagogy review.

## Run tests

```bash
pip install -r requirements.txt
python -m compileall -q app tests
python tests/check_frontend.py
pytest -q -m 'not ai_integration'
```

The separate real-model integration test is `pytest -q tests/test_ai_integration.py -m ai_integration`. It requires Ollama running at `127.0.0.1:11434` and `qwen2.5:0.5b` downloaded. GitHub Actions now has a dedicated job that starts Ollama, downloads the real model weights, and sends a request through the actual app API; this test fails if the API silently falls back to the offline question bank.

## Important scope and safety notes

- The catalogue includes 200+ language identifiers, but a catalogue entry is not a course. The authored CEFR curriculum currently covers French, English and Spanish only; other languages require their own complete, reviewed pathways. 198 pathways (French, English and Spanish, A1–C2) contain 999 authored lessons and remain private until human review. Each course is a draft; do not treat it as reviewed or published. Coverage for all other languages and levels must be assessed per language and capability. Do not advertise every catalogue entry as a complete course.
- The starter question bank is limited; exam support must be expanded with reviewed questions before use for formal certification.
- Exit detection relies on a client signal. Browsers and mobile operating systems cannot guarantee detection of every app switch, device shutdown, network loss or tampering. The server enforces status and time when requests reach it.
- Docker Compose includes a local Ollama model service and automatically pulls the Qwen 1.5B weights into a persistent volume on first start. The multi-hundred-MB/GB model weights are downloaded at installation time, not checked into the source ZIP or Git repository. This first setup needs Internet; inference thereafter is local. Mobile-browser clients still call the server and do not run the model directly on the phone.
- Uploaded files are limited to 10 MB and allowed file extensions, but production needs malware scanning, storage isolation and retention policy.
- SQLite remains the current development database and is not suitable as the final high-traffic international datastore. PostgreSQL migration, HTTPS deployment, secret management, backup/restore drills, monitoring, privacy/legal review, community moderation and real-device release validation remain required before production publication.


## Adaptive language pedagogy (added)

- **Exercises API:** `POST /api/pedagogy/generate` supports language, level (A1–C2, beginner, primary, secondary, BEPC), skill, topic, count and learner difficulties.
- **Correction API:** `POST /api/pedagogy/grade` checks a submitted answer against the question's reference answer and returns feedback/explanation.
- **Language-specific methods:** dedicated practice guidance for English, French, Spanish, Mandarin Chinese, Japanese, Korean, Arabic, Russian, German and Portuguese. Other language identifiers receive a generic safe template rather than a claim of complete curriculum.
- **Chinese practice:** original activities include character, meaning, pinyin, tones in explanations, stroke-count metadata where known, and a writing prompt. The web text field cannot judge handwriting stroke quality or spoken tones; no such capability is claimed.
- **Local AI:** Docker Compose provisions the Ollama engine and downloads `qwen2.5:1.5b` into a persistent volume; environment variables `LUCKY_OLLAMA_URL` and `LUCKY_PEDAGOGY_MODEL` remain configurable. If generation fails, the app uses original built-in questions/templates and labels that path separately. AI-generated questions are marked unverified and must be teacher-reviewed before high-stakes grading.
- **Real model test:** `.github/workflows/lucky-languages-ci.yml` includes a dedicated integration job that downloads `qwen2.5:0.5b` and tests actual model output through the FastAPI endpoint; it rejects offline fallback as a passing result.
- **Exam sources:** the UI links to official exam/resource sites for DELF/DALF/TCF, DELE, Cambridge English, HSK and Goethe. The app stores source references and reuse warnings, not copied copyrighted question papers. Each resource's specific license must be checked before importing it.
- **Testing:** `tests/test_pedagogy.py` verifies exercise endpoint contracts. `tests/test_api.py` covers reviewed-curriculum visibility, repeated-content rejection, account verification, password reset/session revocation and login throttling. These checks are not a substitute for a linguistic expert's review of each course.
- **Scope:** these are starter paths and not a complete, accredited curriculum for every language or official exam. The catalogue does not imply that every language has verified lessons or question banks.
