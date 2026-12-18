#!/usr/bin/env bash
# Is pull request $2 in $1 approved on its exact head by someone other than
# its author? Prints one line saying why. Exit 0 if yes, 1 if no.
#
# GitHub Free gives a private repository no branch protection, so this is
# advisory: it cannot stop a merge, it makes the state visible on the PR.
set -euo pipefail

repo=$1
number=$2
here=$(dirname "$0")

pr=$(gh api "repos/$repo/pulls/$number")
head=$(jq -r .head.sha <<<"$pr")
author=$(jq -r .user.login <<<"$pr")
reviews=$(gh api "repos/$repo/pulls/$number/reviews?per_page=100")

approvers=$(jq -r --arg head "$head" --arg author "$author" \
  -f "$here/approvers-on-head.jq" <<<"$reviews" | paste -sd, -)

if [ -n "$approvers" ]; then
  echo "PR #$number: approved on head $head by $approvers (author: $author)"
  exit 0
fi
echo "PR #$number: no approval on exact head $head by anyone other than $author"
exit 1
