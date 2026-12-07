#!/bin/bash
# weekly.sh - Phase 6: five days of operation of the Digital Games Distribution System.
#
# Runs daily.sh five times. Each day runs its own set of transaction sessions
# (sessions/day1 ... sessions/day5), and each day's Front End sessions read the
# Current User Accounts, Available Games and Games Collection Files that the
# previous day's Back End wrote. Day 1 starts from initial_data/.
#
# Usage:
#   ./weekly.sh [-i] [output dir]
#
#   -i           let each day also run sessions typed at the keyboard (passed to daily.sh)
#   output dir   where the week is written (default: runs/week_<date>_<time>)
#
# Output:
#   <output dir>/day1 ... day5/      everything daily.sh writes for that day
#   <output dir>/end_of_day/dayN_accounts.txt, dayN_games.txt, dayN_collection.txt
#                                    the files after each Daily run, side by side
#
# The week stops early if a day fails, since the next day would have no input files.

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DAILY="$SCRIPT_DIR/daily.sh"
SESSIONS_ROOT="$SCRIPT_DIR/sessions"
INITIAL_DATA="$SCRIPT_DIR/initial_data"
DAYS=5

interactive_flag=""
if [ "${1:-}" = "-i" ]; then
    interactive_flag="-i"
    shift
fi
week_dir="${1:-$SCRIPT_DIR/runs/week_$(date +%Y-%m-%d_%H%M%S)}"
mkdir -p "$week_dir/end_of_day"

# Day 1 reads the starting files
accounts="$INITIAL_DATA/accounts.txt"
games="$INITIAL_DATA/games.txt"
collection="$INITIAL_DATA/collection.txt"

for day in $(seq 1 $DAYS); do
    day_dir="$week_dir/day$day"
    echo "==================== Day $day ===================="
    if ! "$DAILY" $interactive_flag "$SESSIONS_ROOT/day$day" \
            "$accounts" "$games" "$collection" "$day_dir"; then
        echo "weekly.sh: day $day failed, stopping the week"
        exit 1
    fi

    # Keep a copy of the end-of-day files together for comparing the days
    cp "$day_dir/new_accounts.txt"   "$week_dir/end_of_day/day${day}_accounts.txt"
    cp "$day_dir/new_games.txt"      "$week_dir/end_of_day/day${day}_games.txt"
    cp "$day_dir/new_collection.txt" "$week_dir/end_of_day/day${day}_collection.txt"

    # Tomorrow starts from today's Back End output
    accounts="$day_dir/new_accounts.txt"
    games="$day_dir/new_games.txt"
    collection="$day_dir/new_collection.txt"
    echo
done

echo "Week complete. Results in $week_dir"
