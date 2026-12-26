#!/usr/bin/env bash
# Commits everything, opens a pull request, waits for the checks and merges.
# Usage: tools/ship.sh [--no-merge] "Title" "What changed, and what is untested"
# Run it again on the same branch after fixing a conflict or a failed check.
set -euo pipefail
cd "$(dirname "$0")/.."
merge=yes
if [ "${1:-}" = --no-merge ]; then merge=no; shift; fi
title=${1:?Usage: tools/ship.sh [--no-merge] \"Title\" \"Body\"}
body=${2:-}
repo=repos/$(git remote get-url origin | sed -E 's#\.git$##; s#.*[/:]([^/]+/[^/]+)$#\1#')
owner=$(echo "$repo" | cut -d/ -f2)

branch=$(git branch --show-current)
if [ "$branch" = main ]; then
	branch=$(echo "$title" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g' | cut -c1-40)-$(date +%H%M%S)
	git checkout -q -b "$branch"
fi
git add -A
git diff --cached --quiet || git commit -qm "$title"

# Without the full history, a merge can bring back removed code.
if [ "$(git rev-parse --is-shallow-repository)" = true ]; then git fetch -q --unshallow origin main; fi
git fetch -q origin main:refs/remotes/origin/main
if ! git merge -q --no-edit origin/main; then
	echo "CONFLICT with main. Fix these, then run this again:"
	git diff --name-only --diff-filter=U
	exit 1
fi
git push -q -u origin "$branch"

sha=$(git rev-parse HEAD)
pr=$(gh api "$repo/pulls?state=open&head=$owner:$branch" --jq '.[0].number // empty')
[ -n "$pr" ] || pr=$(gh api "$repo/pulls" -f title="$title" -f head="$branch" -f base=main -f body="$body" --jq .number)
echo "Pull request #$pr"
[ "$merge" = yes ] || exit 0

started=$SECONDS
while true; do
	sleep 5
	check=$(gh api "$repo/commits/$sha/check-runs" --jq '.check_runs[] | select(.name == "test") | .status + " " + (.conclusion // "")' || true)
	case "$check" in
		"completed success") break ;;
		completed*) echo "FAILED: the test check says '$check'"; exit 1 ;;
	esac
	if [ "$(gh api "$repo/pulls/$pr" --jq .mergeable || true)" = false ]; then
		echo "CONFLICT: main changed meanwhile. Run this again."
		exit 1
	fi
	if [ -z "$check" ] && [ $((SECONDS - started)) -gt 90 ]; then echo "STUCK: no checks started in 90 s"; exit 1; fi
	if [ $((SECONDS - started)) -gt 400 ]; then echo "STUCK: checks still running after 400 s"; exit 1; fi
done
gh api -X PUT "$repo/pulls/$pr/merge" -f merge_method=squash -f sha="$sha" --jq .message
git checkout -q main
git merge -q --ff-only origin/main
git pull -q --ff-only origin main
echo "Merged #$pr after $((SECONDS - started)) s. On an up-to-date main."
