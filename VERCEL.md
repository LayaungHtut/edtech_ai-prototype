# Branch on Vercel

Deploy this repository as a single project. It serves the compiled SvelteKit page and assets from frontend/build and runs api/branch.py for /api requests. The server uses FastAPI, SQLAlchemy and Neon. The browser uses same-origin requests. Vite, local FastAPI servers and the Drizzle starter scripts are unnecessary on the host.

## Prepare the project

1. Use the existing Neon branch at Alembic revision 002 or a separate empty pilot branch. For an empty branch, configure backend/.env and run python -m alembic upgrade head from backend first. Do not seed hosted accounts. No new migration is needed for an existing 002 branch.
2. From a private Git repository containing this project, choose Add New Project in Vercel. Import the repository. Set Root Directory to the folder containing vercel.json, Framework Preset to Other and Node.js to 24.x. Keep the install, build and output settings from vercel.json. Keep backend and frontend together.
3. Alternatively, from the project root in CMD, run npx vercel link, configure the variables below in the linked project, then run npx vercel --prod. Use the root folder for the project. Do not upload your .env files. The source ZIP can also be extracted to a clean directory before linking.
4. Set the following server variables in Vercel Project Settings → Environment Variables for Production. Redeploy after changes. Keep separate credentials and database branches for any preview deployments.

| Name | Value |
| --- | --- |
| DATABASE_URL | Full pooled Neon postgresql:// connection string including sslmode=require. Use the same branch you migrated. |
| JWT_SECRET | A long random secret. Use the existing backend value or generate a new one with python -c "import secrets; print(secrets.token_hex(32))". |
| PILOT_CODE | A different private teacher registration code, at least 12 characters. Generate with python -c "import secrets; print(secrets.token_urlsafe(18))". Keep it off student links. |

The hosted function forces production cookies and disables demo mode. No PUBLIC_ environment variables are needed. Only add model keys and model IDs for features you want testers to use. Existing AI and Cloudinary settings are listed in backend/.env.example. Do not upload that file as a batch of settings without checking the values. Vercel PDF imports accept up to 4 MiB, one to five pages per request. A smaller page range helps avoid timeouts. The algebra pilot works without AI services.

## Test the production URL

- Open /api/session in a signed-out window. Expect authenticated and demo to be false. Open /api/config and check invite_only is true. A missing function usually indicates the wrong root directory. Check function logs if environment variables are missing.
- Use the deployed HTTPS URL. Select Create an account, choose Teacher and enter PILOT_CODE. Existing teacher accounts on the configured Neon branch can sign in with their saved credentials.
- Open Classrooms → Create algebra lab. In Overview, copy the invite link. Share the entire link privately, including #join=. The invite code grants class membership. Existing registered students can also enter the class code under Classrooms. Account creation is restricted, but existing accounts remain valid.
- Your friend should open the link in a separate browser, register as a student with a test email and a unique password, and start the evaluation. No demo password or teacher code is needed. Their teacher sees the email, answers and hints. Use synthetic data only. To test a second time with fresh questions, invite a separate test account or create a fresh lab.
- Try the factorization with constants 2 and 6 for the first quadratic. Follow the practice prompt, request a clue and complete two fresh checks. Review dates use real time. Return to the teacher overview and click Refresh progress. Use a private link to the production deployment, as Vercel preview access restrictions can prevent visitors from loading it.

## Limitations

This is a small invitation-based pilot. Class invitation links are reusable and do not expire. Changing PILOT_CODE closes the old teacher signup code but does not revoke existing accounts. Keep the link private. There is no email verification, password recovery, or in-app invite rotation. Configure provider spending caps and platform rate limits before expanding access. The bank contains 15 curated questions across eight concepts, with full practice paths concentrated on factorization and quadratic equations.

Run python scripts/check_vercel.py from the project root for an isolated entry-point smoke test. It uses no Neon credentials. Actual deployment, provider connectivity and Vercel routing require a live test.
