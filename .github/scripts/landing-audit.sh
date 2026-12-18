#!/usr/bin/env bash
# After a push to main: did commit $2 land through a pull request that was
# approved on its exact head by someone other than its author, and landed by
# that someone? If not, open one labelled issue naming the commit, and fail.
#
# Detection, not prevention: GitHub Free cannot protect main on a private
# repository, so the card's "the partner lands after approving the exact
# head" holds by agreement, and this makes every breach visible.
set -uo pipefail

repo=$1
sha=$2
pusher=$3
here=$(dirname "$0")
label=landing-audit
problems=()

prs=$(gh api "repos/$repo/commits/$sha/pulls")
number=$(jq -r --arg sha "$sha" '
  ([.[] | select(.merge_commit_sha == $sha)] + [.[] | select(.merged_at != null)])
  | first | .number // empty' <<<"$prs")

if [ -z "$number" ]; then
  problems+=("no pull request is associated with $sha: a direct push to main by $pusher")
else
  pr=$(gh api "repos/$repo/pulls/$number")
  author=$(jq -r .user.login <<<"$pr")
  merged_by=$(jq -r '.merged_by.login // "unknown"' <<<"$pr")
  if [ "$(tr '[:upper:]' '[:lower:]' <<<"$merged_by")" = "$(tr '[:upper:]' '[:lower:]' <<<"$author")" ]; then
    problems+=("PR #$number was landed by its own author ($author)")
  fi
  if ! verdict=$(bash "$here/approved-on-head.sh" "$repo" "$number"); then
    problems+=("$verdict")
  fi
fi

if [ ${#problems[@]} -eq 0 ]; then
  echo "landing $sha: PR #$number, $verdict, landed by $merged_by"
  exit 0
fi

title="Landing audit: ${sha:0:7} on main"
body="Commit \`$sha\` reached \`main\` (pushed by @$pusher) and the landing audit found:"$'\n\n'
for p in "${problems[@]}"; do body+="- $p"$'\n'; done
body+=$'\n'"Per AGENTS.md, the partner lands after approving the exact head. "
body+="Say here what happened and whether a follow-up is needed, then close."

# The label and the issue are created once; a re-run of the same push is a no-op.
gh api -X POST "repos/$repo/labels" -f name="$label" -f color=d93f0b \
  -f description="A push to main that the landing audit could not tie to an approved PR" >/dev/null 2>&1 || true
existing=$(gh api "repos/$repo/issues?labels=$label&state=open&per_page=100" \
  | jq -r --arg t "$title" '.[] | select(.title == $t) | .number' | head -1)
if [ -n "$existing" ]; then
  echo "issue #$existing already open for this landing"
else
  gh api -X POST "repos/$repo/issues" -f title="$title" -f body="$body" -f "labels[]=$label" \
    | jq -r '"opened issue #\(.number): \(.html_url)"'
fi
printf '%s\n' "${problems[@]}"
exit 1
