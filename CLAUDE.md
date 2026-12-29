# NutriSolve: rules for Claude

- Never run `git push` or `git commit`. The user does both themselves.
- After every change, remind the user to commit and push, giving the exact commands to copy: `git add` with the specific files changed, `git commit -m` with a ready-written message, and `git push` with the current branch. Use PowerShell 5.1 syntax (no `&&`).
