#!/usr/bin/env bash
# Merges everything on `next` into `main` as one pull request, which also starts a Windows build.
# Usage: tools/release.sh ["Title"]     Only when a person says to ship the batch.
set -euo pipefail
cd "$(dirname "$0")/.."
repo=repos/$(git remote get-url origin | sed -E 's#\.git$##; s#.*[/:]([^/]+/[^/]+)$#\1#')
title=${1:-"Batch of $(date +%Y-%m-%d)"}

if [ "$(git rev-parse --is-shallow-repository)" = true ]; then git fetch -q --unshallow origin main; fi
git fetch -q origin +main:refs/remotes/origin/main +next:refs/remotes/origin/next
if ! git merge-base --is-ancestor origin/main origin/next; then
	echo "main has work that next lacks. Run: tools/ship.sh \"Bring in main\", then this again."
	exit 1
fi
changes=$(git log --no-merges --reverse --format='- %s' origin/main..origin/next)
if git diff --quiet origin/main origin/next; then echo "Nothing to release"; exit 0; fi

# A copy, so that work pushed to next meanwhile waits for the next batch.
sha=$(git rev-parse origin/next)
branch=batch-$(date +%Y%m%d-%H%M%S)
git push -q origin "$sha:refs/heads/$branch"
pr=$(gh api "$repo/pulls" -f title="$title" -f head="$branch" -f base=main -f body="$changes" --jq .number)
echo "Pull request #$pr"
echo "$changes"

started=$SECONDS
while true; do
	sleep 5
	check=$(gh api "$repo/commits/$sha/check-runs" --jq '[.check_runs[] | select(.name == "test")][0] | select(. != null) | .status + " " + (.conclusion // "")' || true)
	case "$check" in
		"completed success") break ;;
		completed*) echo "FAILED: the test check says '$check'. Fix it with tools/ship.sh, close #$pr, then run this again."; exit 1 ;;
	esac
	if [ -z "$check" ] && [ $((SECONDS - started)) -gt 90 ]; then echo "STUCK: no checks started in 90 s"; exit 1; fi
	if [ $((SECONDS - started)) -gt 400 ]; then echo "STUCK: checks still running after 400 s"; exit 1; fi
done
# A merge commit, not a squash: every change stays a commit of its own that can be undone.
gh api -X PUT "$repo/pulls/$pr/merge" -f merge_method=merge -f sha="$sha" --jq .message
git push -q origin --delete "$branch" || true
git fetch -q origin +main:refs/remotes/origin/main
git push -q origin origin/main:refs/heads/next 2> /dev/null || true # Fails harmlessly if next has moved on.
echo "Released #$pr. The Windows build is on the Releases page in about 2 minutes."
