#!/usr/bin/env bash
# Free failure notification: opens (or comments on) one GitHub issue labelled `seo-alert`.
# GitHub emails the repository owner about new issues/comments and failed workflow runs.
#   scripts/seo/alert.sh "title" "body"
set -uo pipefail
title="$1"; body="$2"
gh label create seo-alert --color d93f0b --description "SEO automation alerts" >/dev/null 2>&1 || true
num=$(gh issue list --label seo-alert --state open --json number --jq '.[0].number' 2>/dev/null || true)
if [ -n "$num" ]; then
  gh issue comment "$num" --body "**$title**

$body" || true
else
  gh issue create --title "$title" --label seo-alert --body "$body

_Opened automatically by the SEO automation. Close it once fixed; a new one opens if it happens again._" || true
fi
