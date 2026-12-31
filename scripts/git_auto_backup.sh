#!/usr/bin/env bash
set -euo pipefail

# FloraCure v2.1 — Automated Safe GitHub Backup & Pre-Push Verification Gate
# Usage: ./scripts/git_auto_backup.sh "feat(scope): meaningful commit message" [--allow-empty-push]

COMMIT_MSG="${1:-}"
ALLOW_EMPTY_PUSH="${2:-}"

if [[ -z "$COMMIT_MSG" ]]; then
  echo "ERROR: Provide a descriptive commit message, e.g. ./scripts/git_auto_backup.sh \"feat(ai): update rag retriever\"" >&2
  exit 2
fi

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

BRANCH="$(git branch --show-current)"
if [[ -z "$BRANCH" ]]; then
  echo "ERROR: Detached HEAD state. Checkout your active development branch before backing up." >&2
  exit 1
fi

REMOTE_URL="$(git remote get-url origin 2>/dev/null || true)"
if [[ -z "$REMOTE_URL" ]]; then
  echo "ERROR: Git remote 'origin' is not configured." >&2
  exit 1
fi

echo "==> Active branch: $BRANCH"
echo "==> Target remote: $REMOTE_URL"

# Ensure HTTP/1.1 & large postBuffer to prevent HTTP 408 timeouts
git config --local http.version HTTP/1.1
git config --local http.postBuffer 524288000
git config --local http.lowSpeedLimit 1000
git config --local http.lowSpeedTime 120

# Stage changes respecting .gitignore
git add -A

# Security & binary guard before commit
FORBIDDEN_FILES="$(git diff --cached --name-only | grep -E '(^\.env($|\.)|^frontend/\.env($|\.)|\.(db|sqlite|sqlite3|pt|pth|ckpt)$|^uploads/|^docs/screenshots/.*\.png$)' | grep -vE '(^frontend/)?\.env\.example$' || true)"
if [[ -n "$FORBIDDEN_FILES" ]]; then
  echo "SECURITY ABORT: Forbidden sensitive or large binary files were staged:" >&2
  echo "$FORBIDDEN_FILES" >&2
  git reset HEAD -- >/dev/null
  exit 3
fi

# Secret content scan on newly added lines
SECRET_HITS="$(git diff --cached --unified=0 -- . ':(exclude)*.md' | grep -E '^\+' | grep -vE '^\+\+\+' | grep -nE '(AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9]{20,}|(ghp_|gho_|github_pat_)[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)' || true)"
if [[ -n "$SECRET_HITS" ]]; then
  echo "SECURITY ABORT: Potential credential/secret detected in staged diff!" >&2
  git reset HEAD -- >/dev/null
  exit 4
fi

# Pre-backup verification checks (never push incomplete or broken code)
echo "==> Running backend syntax check..."
./venv/bin/python -m compileall backend alembic -q

echo "==> Running backend test suite..."
AI_PROVIDER=fallback ./venv/bin/pytest backend/tests -q

echo "==> Running frontend production build..."
npm --prefix frontend run build --silent

# Commit only if there are staged changes
if ! git diff --cached --quiet; then
  git commit -m "$COMMIT_MSG"
  echo "==> Created commit: $(git rev-parse --short HEAD) - $COMMIT_MSG"
else
  echo "==> Working tree clean (no new staged changes)."
  if [[ "$ALLOW_EMPTY_PUSH" != "--allow-empty-push" ]]; then
    # Still verify whether local branch is ahead of origin
    AHEAD="$(git rev-list --count "origin/$BRANCH..$BRANCH" 2>/dev/null || echo "1")"
    if [[ "$AHEAD" == "0" ]]; then
      echo "==> Remote origin/$BRANCH is already up to date at $(git rev-parse --short HEAD)."
      exit 0
    fi
  fi
fi

LOCAL_SHA="$(git rev-parse HEAD)"

# Reliable push with bounded exponential backoff retries (never force-push)
MAX_RETRIES=4
DELAY=2
PUSH_OK=0

for ATTEMPT in $(seq 1 "$MAX_RETRIES"); do
  echo "==> Push attempt $ATTEMPT/$MAX_RETRIES -> origin/$BRANCH ..."
  PUSH_LOG="$(mktemp)"
  if git -c http.version=HTTP/1.1 -c http.postBuffer=524288000 push -u origin "$BRANCH" >"$PUSH_LOG" 2>&1; then
    cat "$PUSH_LOG"
    rm -f "$PUSH_LOG"
    PUSH_OK=1
    break
  fi
  cat "$PUSH_LOG" >&2
  if grep -qE '(without `workflow` scope|Permission denied|Authentication failed|Invalid username or token|HTTP 403|HTTP 401)' "$PUSH_LOG"; then
    rm -f "$PUSH_LOG"
    echo "BLOCKED: Non-retryable GitHub authentication/permission error. Fix token/permissions (e.g., grant 'workflow' scope if pushing .github/workflows/*) and re-run." >&2
    exit 7
  fi
  rm -f "$PUSH_LOG"
  if [[ "$ATTEMPT" -lt "$MAX_RETRIES" ]]; then
    echo "WARN: Push failed (network/timeout). Retrying in ${DELAY}s..." >&2
    sleep "$DELAY"
    DELAY=$((DELAY * 2))
  fi
done

if [[ "$PUSH_OK" -ne 1 ]]; then
  echo "ERROR: Backup push failed after $MAX_RETRIES attempts. Local commit $LOCAL_SHA is preserved." >&2
  exit 5
fi

# Verify remote ref matches local HEAD
REMOTE_SHA="$(git ls-remote --heads origin "refs/heads/$BRANCH" | awk '{print $1}')"
if [[ "$REMOTE_SHA" != "$LOCAL_SHA" ]]; then
  echo "ERROR: Remote verification mismatch! Local=$LOCAL_SHA Remote=${REMOTE_SHA:-none}" >&2
  exit 6
fi

echo "==> BACKUP VERIFIED: origin/$BRANCH == $LOCAL_SHA"
