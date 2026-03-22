# kirothon_14

Repository layout for the LMS crawler and scheduler work.

## Structure

```text
apps/
  lms-crawler/          # Current HY LMS crawler (TypeScript / Playwright)
  ai-scheduler/         # Scheduler, messenger, weather, notification logic (Python)
archive/
  legacy-lms-crawler/   # Older crawler prototype kept for reference
docs/
  specs/                # Requirements, design, and task docs extracted from .kiro
```

## Git Push Checklist

1. Review ignored files with `.gitignore`.
2. Keep `.env.example` only, do not commit real `.env`.
3. Initialize Git at the repository root:

```bash
git init
git add .
git commit -m "Initial import"
```

4. Add a remote and push:

```bash
git remote add origin <your-repo-url>
git branch -M main
git push -u origin main
```
