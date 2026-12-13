#!/usr/bin/env bash
# Keeps SEO automation state (IndexNow submitted/pending lists, logs, weekly report
# history) on a separate `seo-state` branch, checked out at ./seo-state.
# It is never deployed: Hostinger only publishes `main`, so saving state can't trigger a deploy.
#   scripts/seo/state-branch.sh checkout
#   scripts/seo/state-branch.sh save "message"
set -euo pipefail
cmd="${1:-}"
dir="seo-state"
git config --global user.name  "nk-seo-automation[bot]"
git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"

case "$cmd" in
  checkout)
    if git ls-remote --exit-code --heads origin seo-state >/dev/null 2>&1; then
      git fetch --depth 1 origin seo-state
      git worktree add "$dir" FETCH_HEAD
      (cd "$dir" && git checkout -B seo-state)
    else
      git worktree add --detach "$dir"
      (cd "$dir" && git checkout --orphan seo-state && git rm -rf -q . && \
        printf '# SEO automation state\n\nWritten by GitHub Actions. Not deployed.\n' > README.md)
    fi
    ;;
  save)
    msg="${2:-update}"
    cd "$dir"
    git add -A
    if git diff --cached --quiet; then echo "state unchanged"; exit 0; fi
    git commit -q -m "$msg"
    for i in 1 2 3; do
      if git push -q origin HEAD:seo-state; then exit 0; fi
      git fetch -q --depth 1 origin seo-state && git rebase -q FETCH_HEAD || true
      sleep $((i * 5))
    done
    echo "could not push state"; exit 1
    ;;
  *) echo "usage: $0 checkout|save [message]"; exit 2 ;;
esac
