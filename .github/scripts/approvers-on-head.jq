# Input: the array from GET /repos/{owner}/{repo}/pulls/{n}/reviews.
# Arguments: $head (the PR's current head SHA), $author (the PR author's login).
# Output: the logins whose latest decisive review is an APPROVED on exactly
# $head, excluding the author. A later CHANGES_REQUESTED or a dismissal
# cancels an earlier approval, as it does on GitHub; a COMMENTED review
# changes nothing.
[ .[] | select(.state == "APPROVED" or .state == "CHANGES_REQUESTED" or .state == "DISMISSED") ]
| group_by(.user.login | ascii_downcase)
| map(max_by(.submitted_at))
| map(select(
    .state == "APPROVED"
    and .commit_id == $head
    and (.user.login | ascii_downcase) != ($author | ascii_downcase)
  ))
| .[].user.login
