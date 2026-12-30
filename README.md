# Branch · Algebra classroom pilot

## Invite a friend on Vercel

Follow [VERCEL.md](VERCEL.md) from the repository root. Create an algebra lab in Classrooms and copy the student invitation from Overview. The hosted pilot requires PILOT_CODE for teacher registration.

## Profile settings

Students and teachers can open Profile beside Sign out or tap their initials there after saving a name. Change the display name and avatar color under Profile. Changing your password signs out other sessions. Shared demo passwords are fixed.

Before deploying this version to an existing database, run `python -m alembic upgrade head` from `backend` to apply revision 003.

## Start with Neon PostgreSQL

Use Python 3.12+ and Node 24+ (Node 26 recommended locally). Install dependencies with `python -m pip install -r backend/requirements.txt` and `npm ci --prefix frontend`. Copy backend/.env.example to backend/.env and set DATABASE_URL to the full connection string for a dedicated Neon development branch including sslmode=require. An existing shell DATABASE_URL takes precedence. Keep the URL on the backend.

Run npm run dev from the repository root. It applies Alembic migrations to the configured database and starts FastAPI and Vite. Open http://localhost:5173 and register a teacher. Hosted databases start without sample accounts.

## Offline demo

Run npm run dev:demo from the repository root to use backend/branch.db and seed local accounts. This isolated SQLite database does not sync to Neon. For manual demo commands set BRANCH_SQLITE_DEMO=1, APP_ENV=local and DATABASE_URL=sqlite:///branch.db in a disposable shell before migrating and seeding.

## Demonstration
Local-only accounts student@branch.test and teacher@branch.test share password `branch-demo`. The seed is idempotent. For a fresh journey with `npm run dev:demo`, set `BRANCH_DEMO_FILE` to a different SQLite filename (or set `DATABASE_URL` when migrating and seeding manually). Sample data includes two completed evaluations.

1. Choose Student demo. Start the evaluation and select (x+2)(x+6). Submit and review Factorization.
2. Inspect the area model. Choose Guided practice and request a clue. Answer (x+4)(x+5).
3. Select Practice Factorization, then Unseen quiz. Solve the rectangle and difference-of-squares questions in separate checks. Inspect Reviews. Wait for the due date to verify retention. The backend test advances a controlled clock for this step.
4. Sign out. Choose Teacher demo to see evidence, open Class mistakes and publish a targeted question in Class studio. Quadratics needs its own successful checks.
5. For a new class register a teacher, create a classroom, copy the invite code and use Class studio to add a curriculum, concepts and questions. Register a student in another browser and join using that code.

Use a shared family ID for variants. Every exposed family is excluded from future draws for that student in that classroom. Write separate families for evaluation, practice and at least three checks. Some sample nodes illustrate the hierarchy only. The finite pool stops when exhausted.

## Hosted services
Copy backend/.env.example to backend/.env and keep credentials there. For Neon use the PostgreSQL connection URL with TLS and permissions for vector. Run migrations against a dedicated development branch before serving it. Demo seeding is disabled outside local SQLite. For local PostgreSQL without Neon, docker compose up --build starts an empty class database, API and Vite server. Use synthetic data only.

Set OPENROUTER_API_KEY on the backend. All AI tasks default to openrouter/free. Optional task overrides are listed in backend/.env.example. Only the submitted text and topic go to tutoring. Teachers can submit pasted notes for draft generation. Never paste personal data. Cloudinary uploads are public classroom illustrations only. Disable credentials to turn these features off.

Deployment checklist for a private staging environment
- Set APP_ENV=staging and a random JWT_SECRET of at least 32 bytes. Use HTTPS and one origin. Proxy /api to FastAPI. Build the prerendered site with npm run build from frontend. Serve frontend/build with the same-origin FastAPI routes. The Vite dev proxy only serves development.
- Protect registration and provider traffic at the gateway, limit body sizes and rate, restrict public docs, review retention and vendor processing and back up the database. Complete security and privacy review before live student use.
- Never expose the local demo to the public.

## Teacher PDF workflow
Install the updated backend requirements and restart FastAPI. Use Class studio > Import from PDF. Select an unlocked PDF up to 12 MiB, a starting page and one to five pages. Check equations and wording, then analyze the transcript. Select a proposed concept to populate the five teaching modes in the existing concept editor. Choose a curriculum and review before saving. Link suggested prerequisites manually.

Select a matching class topic for question generation. Review the answer, distractors, hints, audience and question family before approving publication. Drafts live in this browser view only. Changing the selected class topic or leaving Class studio clears the import. Importing a draft replaces corresponding unsaved editor fields. Paste corrected text directly if OCR is unavailable.

The original file is read in memory on the backend. OCR sends selected JPEG page images to OpenRouter. Analysis and question generation send the edited transcript to OpenRouter. Review provider policies and avoid personal or sensitive content. No PDF goes to Cloudinary. See docs/AI_PROVIDER_DESIGN.md for configuration.

## Tests
Run python -m pytest -q from backend. In frontend run npm run check, npm run build, npx playwright install chromium and npx playwright test. Browser tests start both apps on ports 8112 and 5188 with a disposable database.

## Scope
See docs for design and release gates. The pilot uses single-question timed MCQs, rule-based distractor suggestions, server-side grading and a shared role-aware workspace. The map uses an indented concept list and prerequisite links. Retention uses a schedule and progress bars. Class counts group by topic. The provider adapter supports text requests and structured question drafts. Bulk document processing, general assignment workflows, full administration, production operational controls and advanced graph and chart controls remain future work.
