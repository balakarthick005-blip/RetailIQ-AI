# GitHub cleanup checklist

Do not publish until checking what is already tracked. Append missing lines to .gitignore (do not overwrite your existing file):

```gitignore
.venv/
__pycache__/
*.pyc
*.class
.env
.env.*
!.env.example
!**/.env.example
.retailiq_state/
reports/
data/processed/
*.credential.xml
*.log
database/load_data.sql
```

Keep real store data outside the repository; if any actual data was put in data/raw, exclude it too. Export the current n8n workflow to a private backup first. For the public copy, remove email addresses, SMTP credential references/IDs, pinned data and any secrets. Retain the expressions and local-only endpoints if useful.

Review `git status --short`, `git diff --stat`, and `git diff --cached` before committing. .gitignore does not remove files already tracked: inspect `git ls-files` for sensitive items, then selectively untrack confirmed unwanted files using `git rm --cached -- <path>` (add -r for a directory) if needed. Do not delete the local working files. If a credential was committed, revoke/rotate it and clean repository history before publishing. Do not share the credential file in LOCALAPPDATA.

Suggested repository description: Local retail intelligence MVP with Oracle JDBC ETL, Python analytics, Streamlit, CrewAI/Gemini and n8n email automation.
