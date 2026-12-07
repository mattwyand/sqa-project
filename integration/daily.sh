#!/bin/bash
# daily.sh - Phase 6: one day of operation of the Digital Games Distribution System.
#
#   1. Runs the Front End once for every transaction session in a sessions folder,
#      saving each session's Daily Transaction File in its own file.
#   2. Concatenates those files into one Merged Daily Transaction File.
#   3. Runs the Back End with the Merged Daily Transaction File and today's data
#      files, producing tomorrow's data files.
#
# The Front End (C++) and the Back End (Python) are separate programs. They only
# share data through the text files named below.
#
# Usage:
#   ./daily.sh [-i] <sessions dir> <accounts file> <games file> <collection file> <output dir>
#
#   -i               after the scripted sessions, also run sessions typed at the keyboard
#   sessions dir     folder of session input files (*.txt), run in name order
#   accounts file    today's Current User Accounts File
#   games file       today's Available Games File
#   collection file  today's Games Collection File
#   output dir       where this day's files are written:
#        sessions/       a copy of the session inputs that were run
#        transactions/   one Daily Transaction File per session (session_NN.atf)
#        frontend_logs/  the Front End's terminal output for each session
#        merged_transactions.txt   the Merged Daily Transaction File
#        backend_log.txt           the Back End's terminal output (ERROR lines)
#        new_accounts.txt, new_games.txt, new_collection.txt   the Back End's output
#
# Exit status: 0 if the day ran, 1 if the Front End could not be built, an input
# was missing, or the Back End stopped with a fatal error (no new files then).

set -u

# ---- Paths of the two programs, relative to this script ----
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
FRONTEND_DIR="$REPO_DIR/frontend/phase2"
FRONTEND="$FRONTEND_DIR/frontend"
BACKEND="$REPO_DIR/backend/main.py"

# The Back End needs Python 3 (python3 on Linux/macOS, python on some systems)
PYTHON=$(command -v python3 || command -v python)

# The line the Front End writes at the end of a session, used as the empty session
# that closes the Merged Daily Transaction File (same format as the Front End's 00 line)
END_OF_DAY_LINE="00                    000000.00"

usage() {
    echo "Usage: $0 [-i] <sessions dir> <accounts file> <games file> <collection file> <output dir>"
    exit 1
}

# ---- Read the command line ----
interactive=0
if [ "${1:-}" = "-i" ]; then
    interactive=1
    shift
fi
[ $# -eq 5 ] || usage
sessions_dir="$1"
accounts_in="$2"
games_in="$3"
collection_in="$4"
out_dir="$5"

for input in "$accounts_in" "$games_in" "$collection_in"; do
    [ -f "$input" ] || { echo "daily.sh: input file not found: $input"; exit 1; }
done
[ -d "$sessions_dir" ] || { echo "daily.sh: sessions folder not found: $sessions_dir"; exit 1; }
[ -n "$PYTHON" ] || { echo "daily.sh: Python 3 is needed to run the Back End"; exit 1; }

# ---- Build the Front End so the day always runs the latest code ----
if ! make -s -C "$FRONTEND_DIR" >/dev/null; then
    echo "daily.sh: the Front End did not build"
    exit 1
fi

# ---- Start with a clean output folder (the Front End appends to its transaction file) ----
rm -rf "$out_dir"
mkdir -p "$out_dir/sessions" "$out_dir/transactions" "$out_dir/frontend_logs"
merged="$out_dir/merged_transactions.txt"

# Every Front End session of the day reads the same start-of-day files, so copy them in
# once; the Front End never changes them
cp "$accounts_in"   "$out_dir/old_accounts.txt"
cp "$games_in"      "$out_dir/old_games.txt"
cp "$collection_in" "$out_dir/old_collection.txt"

session_number=0

# Runs one Front End session. $1 is the session input file, or "-" for the keyboard.
run_session() {
    session_number=$((session_number + 1))
    local name
    name=$(printf "session_%02d" "$session_number")
    local transactions="$out_dir/transactions/$name.atf"

    if [ "$1" = "-" ]; then
        # Interactive: the user types the session. Save what they type as the session's
        # input file, and what the Front End prints as its log, like a scripted session
        tee "$out_dir/sessions/$name.txt" | "$FRONTEND" "$out_dir/old_accounts.txt" \
            "$out_dir/old_games.txt" "$out_dir/old_collection.txt" "$transactions" \
            | tee "$out_dir/frontend_logs/$name.out"
    else
        cp "$1" "$out_dir/sessions/$name.txt"
        "$FRONTEND" "$out_dir/old_accounts.txt" "$out_dir/old_games.txt" \
            "$out_dir/old_collection.txt" "$transactions" \
            < "$1" > "$out_dir/frontend_logs/$name.out" 2>&1
    fi

    # The Front End only writes its file at logout; a session with no logout has no transactions
    [ -e "$transactions" ] || : > "$transactions"
    echo "  Front End $name: $(grep -c . "$transactions") transaction line(s)"
}

# ---- 1. Run the Front End once per session ----
echo "Running Front End sessions from $sessions_dir"
found=0
for session in "$sessions_dir"/*.txt; do
    [ -e "$session" ] || continue
    found=1
    run_session "$session"
done
[ $found -eq 1 ] || [ $interactive -eq 1 ] || echo "  (no session files found)"

if [ $interactive -eq 1 ]; then
    while true; do
        read -r -p "Run an interactive Front End session? [y/N] " answer < /dev/tty
        case "$answer" in
            y|Y|yes) echo "Type the session. Press Ctrl-D when it is finished.";
                     run_session "-" < /dev/tty ;;
            *) break ;;
        esac
    done
fi

# ---- 2. Concatenate the session files into the Merged Daily Transaction File ----
: > "$merged"
for transactions in "$out_dir"/transactions/*.atf; do
    [ -e "$transactions" ] || continue
    # sed adds a missing final newline, so the last line of one file can't join the next
    sed -e '$a\' "$transactions" | grep -v '^$' >> "$merged"
done
echo "$END_OF_DAY_LINE" >> "$merged"
echo "Merged $(grep -c . "$merged") line(s) into $merged"

# ---- 3. Run the Back End on the merged file ----
echo "Running Back End"
"$PYTHON" "$BACKEND" "$merged" \
    "$out_dir/old_accounts.txt" "$out_dir/old_games.txt" "$out_dir/old_collection.txt" \
    "$out_dir/new_accounts.txt" "$out_dir/new_games.txt" "$out_dir/new_collection.txt" \
    > "$out_dir/backend_log.txt" 2>&1
status=$?
sed 's/^/  /' "$out_dir/backend_log.txt"

if [ $status -ne 0 ]; then
    echo "daily.sh: the Back End stopped with a fatal error; no new files were written"
    exit 1
fi
echo "New files written to $out_dir/new_accounts.txt, new_games.txt, new_collection.txt"
exit 0
