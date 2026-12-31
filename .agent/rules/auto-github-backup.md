# FloraCure v2.1 — Automated GitHub Backup Rule

Whenever you finish implementing a feature, code change, bug fix, or debugging task in `/Users/sameerjain/Documents/floracure version-2.1`:

1. Verify all work is complete and not half-finished.
2. Run `./scripts/git_auto_backup.sh "<type>(<scope>): <clear summary>"` using `BypassSandbox: true` (required for network push to GitHub).
3. The script enforces before pushing:
   - Secrets & forbidden file guard (blocks `.env`, `.db`, `.pt`, `.pth`, `.ckpt`, `uploads/`, `docs/screenshots/**/*.png`, and API keys; keeps `.env.example`).
   - Backend syntax (`compileall`), complete `pytest backend/tests`, and `frontend` production build (`vite build`).
   - Automatic retries with backoff (`HTTP/1.1`, `http.postBuffer=524288000`) to avoid HTTP 408 timeouts.
   - Verification that `origin/<current-branch>` matches local `HEAD` without force-pushing or overwriting other branches.
4. Report the verified commit hash, remote branch, and backup status to the user. If checks or push fail, report the failure explicitly instead of claiming a backup succeeded.
5. **Honor explicit user overrides:** If a specific prompt explicitly instructs `"Do not commit, push or deploy"`, follow the user's explicit instruction for that task and confirm cleanly before committing.
