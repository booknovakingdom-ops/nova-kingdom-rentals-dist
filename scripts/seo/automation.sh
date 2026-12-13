#!/usr/bin/env bash
# Glue used by the SEO workflows (needs GH_TOKEN, GITHUB_REPOSITORY and the seo-state checkout).
#   automation.sh track REPORT_DIR MODE      sync repair PRs, update the issue tracker, write the status report
#   automation.sh status-issue FILE [comment] put the report in the pinned "SEO status" issue
#                                             (body edit = no email; "comment" also emails — used weekly)
#   automation.sh maybe-repair MODE           start seo-auto-repair only if the tracker + guards say so
#   automation.sh alert KEY DEDUPE TITLE BODY open/comment the seo-alert issue unless the same DEDUPE text was alerted this week
set -uo pipefail
R="${GITHUB_REPOSITORY:-booknovakingdom-ops/nova-kingdom-rentals-dist}"
S=seo-state
cmd="$1"; shift

case "$cmd" in
  track)
    dir="$1"; mode="$2"
    # 1) did the owner merge or close any repair PR?
    nums=$(python3 -c "import json;print(' '.join(sorted({str(i['pr']) for i in json.load(open('$S/issues.json')).get('issues',{}).values() if i.get('status')=='fix-proposed' and i.get('pr')})))" 2>/dev/null || true)
    echo "{" > /tmp/prs.json; first=1
    for n in $nums; do
      j=$(gh api "repos/$R/pulls/$n" --jq '{state, merged}' 2>/dev/null) || continue
      [ $first = 1 ] || echo "," >> /tmp/prs.json; first=0
      echo "\"$n\": $j" >> /tmp/prs.json
    done
    echo "}" >> /tmp/prs.json
    python3 scripts/seo/issue_tracker.py sync-prs /tmp/prs.json --state "$S"
    # 2) detect / resolve / confirm
    args=()
    for k in validate live gsc content; do [ -f "$dir/$k.json" ] && args+=("--$k" "$dir/$k.json"); done
    python3 scripts/seo/issue_tracker.py update --state "$S" "${args[@]}" --out "$dir/tracker.json"
    # 3) report
    python3 scripts/seo/status_report.py --state "$S" --in "$dir" --mode "$mode" --out "$dir/status.md"
    mkdir -p "$S/reports/$mode" && cp "$dir/status.md" "$S/reports/$mode/$(date -u +%F).md"
    ;;
  status-issue)
    file="$1"; comment="${2:-}"
    gh label create seo-status --color 1d76db --description "Live SEO status report" >/dev/null 2>&1 || true
    num=$(gh issue list --label seo-status --state open --json number --jq '.[0].number' 2>/dev/null || true)
    if [ -z "$num" ]; then
      gh issue create --title "SEO status (updated automatically)" --label seo-status --body-file "$file" >/dev/null || true
    else
      gh issue edit "$num" --body-file "$file" >/dev/null || true
      [ -n "$comment" ] && gh issue comment "$num" --body-file "$file" >/dev/null || true
    fi
    ;;
  maybe-repair)
    mode="$1"
    open=$(gh api "repos/$R/pulls?state=open&per_page=100" --jq '[.[]|select(.head.ref|startswith("seo-fix/") or startswith("seo-proposal/"))]|length' 2>/dev/null || echo 0)
    if python3 scripts/seo/issue_tracker.py select --state "$S" --mode "$mode" --open-prs "$open" --out /tmp/sel.json | tee /dev/stderr | grep -q '^RUN'; then
      gh workflow run seo-auto-repair.yml -f mode="$mode" && echo "Started seo-auto-repair ($mode)."
    fi
    ;;
  alert)
    key="$1"; dedupe="$2"; title="$3"; body="$4"
    if python3 scripts/seo/issue_tracker.py alert-gate --state "$S" --key "$key" --message "$dedupe"; then
      bash scripts/seo/alert.sh "$title" "$body"
    else
      echo "Same alert already sent in the last 7 days — not repeated."
    fi
    ;;
esac
