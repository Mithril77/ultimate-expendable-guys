#!/usr/bin/env bash
# Commits everything, brings in the latest work, runs the unit tests and pushes to `next` as one commit.
# Usage: tools/ship.sh "Title" "What changed, and what is untested"
# Run it again after fixing a conflict or a failed test. tools/release.sh takes `next` to `main`.
set -euo pipefail
cd "$(dirname "$0")/.."
title=${1:?Usage: tools/ship.sh \"Title\" \"Body\"}
body=${2:-}

git checkout -q --detach # So that no local branch ends up with half-shipped commits.
git add -A
if ! git diff --cached --quiet || [ -e "$(git rev-parse --git-path MERGE_HEAD)" ]; then git commit -qm "$title"; fi

# Without the full history, a merge can bring back removed code.
if [ "$(git rev-parse --is-shallow-repository)" = true ]; then git fetch -q --unshallow origin main; fi

for try in 1 2 3; do
	git fetch -q origin +main:refs/remotes/origin/main +next:refs/remotes/origin/next
	for base in origin/next origin/main; do
		if ! git merge -q --no-edit "$base"; then
			echo "CONFLICT with $base. Fix these, then run this again:"
			git diff --name-only --diff-filter=U
			exit 1
		fi
	done
	parents=(-p origin/next)
	git merge-base --is-ancestor origin/main origin/next || parents+=(-p origin/main)
	if git diff --quiet origin/next HEAD && [ ${#parents[@]} = 2 ]; then echo "Nothing to ship"; exit 0; fi

	if git diff --name-only origin/next HEAD | grep -qvE '\.md$'; then
		tools/setup.sh > /dev/null
		if ! /tmp/godot/godot --headless --path . res://tests/run_tests.tscn > /tmp/godot/tests.log 2>&1 ||
			grep -qE '^SCRIPT ERROR: (Parse|Compile) Error' /tmp/godot/tests.log; then # Tests can pass without a script that doesn't compile.
			echo "FAILED: the unit tests, or a script does not compile. Nothing was pushed."
			grep -E '^FAIL|ERROR' /tmp/godot/tests.log | head -20 || true
			exit 1
		fi
	fi

	commit=$(git commit-tree "HEAD^{tree}" "${parents[@]}" -m "$title" -m "$body")
	if git push -q origin "$commit:refs/heads/next"; then
		git fetch -q origin +next:refs/remotes/origin/next
		git reset -q --hard "$commit"
		git checkout -q -B next origin/next 2> /dev/null || true # Another worktree may have it.
		echo "Pushed to next: $(git log -1 --format='%h %s' "$commit")"
		exit 0
	fi
	echo "Someone else pushed first. Trying again."
done
echo "STUCK: could not push to next after 3 tries"
exit 1
