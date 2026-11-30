#!/bin/zsh
# Auto-commit & push clean source/rules/skills changes in /Users/wonjonghyuk/Downloads/volcanokit to GitHub.
# Blocks and alerts if any secret pattern or file > 5MB is staged.

set -u
REPO="/Users/wonjonghyuk/Downloads/volcanokit"
LOCK="/tmp/volcanokit_autosync.lock"
LOG="/tmp/volcanokit_autosync.log"

if ! mkdir "$LOCK" 2>/dev/null; then
  exit 0
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

cd "$REPO" || exit 1

if [ ! -d ".git" ]; then
  echo "[$(date '+%F %T')] Not a git repo, skipping." >> "$LOG"
  exit 0
fi

# Exit fast if clean
if [ -z "$(git status --porcelain)" ]; then
  exit 0
fi

git add -A

# Security guard: scan staged diff & file sizes before committing
STAGED_FILES=$(git diff --cached --name-only)
if [ -z "$STAGED_FILES" ]; then
  exit 0
fi

while IFS= read -r f; do
  [ -f "$f" ] || continue
  sz=$(stat -f%z "$f" 2>/dev/null || echo 0)
  if [ "$sz" -gt 5242880 ]; then
    echo "[$(date '+%F %T')] ABORTED: staged file exceeds 5MB: $f ($sz bytes)" >> "$LOG"
    git reset -q
    exit 2
  fi
done <<< "$STAGED_FILES"

if git diff --cached -U0 | grep -qE "(\+.*(AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|xoxb-[0-9A-Za-z-]+|BEGIN [A-Z ]*PRIVATE KEY))"; then
  echo "[$(date '+%F %T')] ABORTED: secret pattern detected in staged diff!" >> "$LOG"
  git reset -q
  exit 3
fi

MSG="auto-sync: $(date '+%Y-%m-%d %H:%M:%S')"
if git commit -m "$MSG" >> "$LOG" 2>&1; then
  if git push origin main >> "$LOG" 2>&1; then
    echo "[$(date '+%F %T')] Pushed: $MSG" >> "$LOG"
  else
    echo "[$(date '+%F %T')] Push failed (will retry next cycle)" >> "$LOG"
  fi
fi
