# NutriSolve — deployment checklist

This repository currently contains a starter scaffold on `main`. The fully working Sprint 1 source code is **on the Windows development machine** (`C:\Users\Hp\NutriSolve`) and must be pushed before Vercel deployment. Do not deploy the scaffold as if it were the completed app.

## 1. Push the complete Sprint 1 code from Windows

In PowerShell:

```powershell
cd C:\Users\Hp\NutriSolve
git status
git remote -v
git ls-files backend/.env
git ls-files | Select-String -Pattern '(^|/)(\.env|\.venv|node_modules|run/)|\.bak$'
```

**Stop if secrets or local database files are tracked.** Never copy `backend/.env` to GitHub, chat, or Vercel source code.

If `origin` is missing:

```powershell
git remote add origin https://github.com/moeenmirza26-jpg/NutriSolve.git
```

The remote `main` branch **already contains a different starter history**. Do **not** use `git push --force` or `git pull --allow-unrelated-histories` blindly. Prefer preserving the local working Sprint 1 history on its own branch:

```powershell
git branch deployment/sprint1-local
git push -u origin deployment/sprint1-local
```

Then compare that branch with the remote scaffold and agree on an integration plan; merge only after checking the diff and verifying secrets are absent. Because the remote and local histories may differ, a pull request may not be possible until histories have been safely reconciled.

## 2. Neon database

Set `DATABASE_URL` in Vercel **backend project environment variables** to the Neon connection string, never in Git. Keep SSL enabled. Confirm the authentication and patient schema initialization scripts have been run against the intended Neon database. Use only synthetic patients in this demo.

## 3. FastAPI Vercel project

After complete source code is uploaded:

- Create a Vercel project from this GitHub repository.
- Root Directory: `backend`.
- Check the actual `main.py` FastAPI entry point and current Vercel Python runtime conventions before setting build/output rules.
- Confirm `backend/requirements.txt` includes FastAPI, database driver, auth/JWT and hashing dependencies.
- Set the required environment variables: `DATABASE_URL` and the **same configured JWT secret key name used by the code**. Generate a strong production secret separately; do not commit it.
- Deploy, then test `/health`, `/health/db`, `/docs` and protected endpoints.

## 4. Vue/Vite Vercel project

- Create another Vercel project from the same repository.
- Root Directory: `frontend`.
- Framework: Vite; build command `npm run build`; output `dist`.
- Production `/api` routes must reach the deployed FastAPI URL. **The local Vite proxy does not operate on Vercel.** Configure tested Vercel rewrites (or update the client API base URL and backend CORS) after backend URL is known.
- If using Vue Router history paths, add an SPA fallback rewrite without overriding API routes.
- Test registration, login, JWT-protected profile retrieval, dietitian assignment, and nutrition calculator using synthetic data.

## 5. Before a public demonstration

- Keep the GitHub repository private until a secret/history review is complete.
- Check unassigned-patient access, dietitian-only nutrition endpoint, password and role restrictions, and invalid nutrition inputs.
- Verify no real patient data are present and give the prototype a non-clinical-use notice.
- Treat serverless database connections, migrations and operational logs carefully.

**Not yet complete:** GitHub source synchronization, remote code validation, Vercel project creation, production API routing, and live deployment verification.
