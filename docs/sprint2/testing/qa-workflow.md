# QA workflow

Branch: `development/muddassar`. Moeen owns the backend, Affan the frontend, Muddassar QA.

```text
Get team work -> Write test cases -> Commit and push -> Run tests
      ^                                                    |
      |                                                    v
Retest fixes <- Raise bugs in Jira <- Commit and push <- Write results
```

## Rules

- Commit, push and merge manually, in PowerShell, one command at a time.
- Name each file in `git add`. Never use `git add .` or `git add -A`.
- No `Co-Authored-By` or other AI attribution in commit messages or pull requests.
- Include the Jira ticket in the commit message.
- Ask before changing application code, or running a test that writes to a database.
- Use synthetic data only. Never commit `backend/.env`, passwords, keys or tokens.

## Step 1: Get Affan's and Moeen's work

Their work is merged into `main`, so merging `main` brings in both.

```powershell
git status
```

```powershell
git fetch origin
```

```powershell
git merge origin/main -m "Merge main into development/muddassar"
```

```powershell
git push origin development/muddassar
```

If the merge reports a conflict, stop and ask for help.

After the merge:

- If new `backend/init_*_db.py` files arrived, run them.
- If `frontend/package-lock.json` changed, run `npm.cmd ci --prefix frontend`.
- Restart the app with `.\Start-NutriSolve.cmd`.

## Step 2: Choose what to test

| Order | Screen (Affan) | Ticket |
|---|---|---|
| 1 | Conditions and allergies | KAN-90 |
| 2 | Food preferences and budget | KAN-93, KAN-102 |
| 3 | Recipe list and management | KAN-97 |
| 4 | Weight goal | KAN-104 |
| 5 | Nutrition requirements | KAN-103 |

For Moeen's work, retest the bug fixes KAN-108 to KAN-116.

## Step 3: Write the test cases

For each case, write what it checks, the steps and the expected result. Check the existing tests first
(`backend/tests`, `backend/test_main.py`, `frontend/tests`) so cases are not repeated.

## Step 4: Commit the test cases

Replace the file name and `<number>`.

```powershell
git add <test file>
```

```powershell
git commit -m "test: add KAN-<number> test cases"
```

```powershell
git push origin development/muddassar
```

## Step 5: Run the tests

`git status` must show a clean tree. Note the tested commit:

```powershell
git rev-parse HEAD
```

Backend (from the `backend` folder):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```powershell
.\.venv\Scripts\python.exe -m unittest test_main -v
```

Frontend automated tests (from the `frontend` folder):

```powershell
node --test tests/*.test.js
```

Frontend manual tests: use each screen in the browser and record pass or fail. This writes to the local database.

Database tests (`test_*_database.py`) run only on a temporary test database, never on `nutrisolve_dev`.

## Step 6: Write the results

File: `docs/sprint2/testing/KAN-<number>-results.md`

- Ticket, date and tester
- Commit hash tested
- Source files and test files
- Exact command run
- Each case: check, expected, actual, pass or fail
- Real output, including failures and skipped tests
- Bugs found and what is not covered

## Step 7: Commit the results

```powershell
git add docs/sprint2/testing/KAN-<number>-results.md
```

```powershell
git commit -m "KAN-<number>: record test results"
```

```powershell
git push origin development/muddassar
```

## Step 8: Raise bugs in Jira

One Bug per problem. Link it to the ticket. Assign Affan for frontend bugs, Moeen for backend bugs.

Each description has:

- Where the error occurs (screen or route, file and lines)
- What you were doing and the steps to reproduce
- Expected and actual results
- The code block
- The likely cause, and what was not verified

## Step 9: Retest the fixes

When a fix arrives, repeat Step 1, run the tests again on the new commit and record new results
(Steps 5 to 7). Move the bug to Done only after its test passes.

## Step 10: Open a pull request

Open `main...development/muddassar` on GitHub, list what was tested, what failed and what was not tested,
and ask a teammate to review it.

If code or tests change after a run, the old result no longer counts: commit, run again, record again.
