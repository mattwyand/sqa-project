#!/bin/bash
# test_week.sh - Phase 6 integration test: runs the whole week again and checks that
# every day's Back End output matches the checked expected files.
#
# Usage:   ./test_week.sh
#
# expected/dayN_accounts.txt, dayN_games.txt, dayN_collection.txt were checked by hand
# against the week's transaction sessions (see the Phase 6 report). A difference means
# a change to the Front End, the Back End or the scripts altered the system's behaviour.
# Exits with 0 if all 15 files match.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
run_dir="$SCRIPT_DIR/test_runs/$(date +%Y-%m-%d_%H%M%S)"

if ! "$SCRIPT_DIR/weekly.sh" "$run_dir" > /dev/null; then
    echo "FAIL: the week did not finish (see $run_dir)"
    exit 1
fi

passed=0
failed=0
for expected in "$SCRIPT_DIR"/expected/day*.txt; do
    name=$(basename "$expected")
    if diff "$expected" "$run_dir/end_of_day/$name" > /dev/null; then
        echo "$name: PASS"
        passed=$((passed + 1))
    else
        echo "$name: FAIL"
        diff "$expected" "$run_dir/end_of_day/$name" | sed 's/^/    /'
        failed=$((failed + 1))
    fi
done

echo "Total: $((passed + failed))  Passed: $passed  Failed: $failed"
[ "$failed" -eq 0 ]
