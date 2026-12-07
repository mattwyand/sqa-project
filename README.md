# sqa-project

Game Distribution System (Steam-like) for CSCI 3060U.

- **Front End** (C++): `frontend/` holds **Front End A**, the front end chosen for our team in Phase 4.
  It replaced our own Front End, which is still in the git history (up to the Phase 3 merge).
- **Back End** (Python): `backend/` is the overnight batch processor.

## Front End A

```bash
cd frontend/phase2
make                    # builds ./frontend
./frontend data/users.txt data/games.txt data/collection.txt transout.atf
```

Its 147 requirements tests:

```bash
cd frontend/phase3
./run_tests.sh          # builds the Front End, runs every test, then checks the results
```

## Back End

```bash
cd backend
python main.py merged_transactions.txt old_accounts.txt old_games.txt old_collection.txt \
               new_accounts.txt new_games.txt new_collection.txt
```

Failed constraints and fatal errors are printed on the terminal as `ERROR: <msg>` lines.

## Back End unit tests (Phase 5)

`backend/tests/` holds the pytest unit tests: one file per Back End module, 109 tests,
100% statement coverage. `DataFile.read` also has a full path-coverage suite
(`TestDataFileReadPathCoverage` in `tests/test_data_files.py`).

```bash
cd backend
python -m pip install pytest pytest-cov     # once
python -m pytest                            # run all tests
python -m pytest --cov=. --cov-report=term-missing   # with statement coverage
```

In PyCharm: open the `backend` folder, right-click `tests`, then **Run 'pytest in tests'**
(or **Run 'pytest in tests' with Coverage**).

## Phase 6: Integration (Daily and Weekly scripts)

`integration/` runs the Front End and the Back End together as a working system.
The two programs stay separate and only share the text files.

```bash
cd integration
./weekly.sh                    # five days, written to runs/week_<date>_<time>/
./weekly.sh runs/week_final    # the week handed in for Phase 6
./weekly.sh -i                 # same, but each day can also take sessions typed at the keyboard
./test_week.sh                 # integration test: reruns the week and checks all 15 end-of-day files

# one day on its own
./daily.sh sessions/day1 initial_data/accounts.txt initial_data/games.txt \
           initial_data/collection.txt runs/one_day
```

- `daily.sh` runs the Front End once per session file in a folder (each session's
  Daily Transaction File is saved separately), concatenates them into
  `merged_transactions.txt`, then runs the Back End on it.
- `weekly.sh` calls `daily.sh` five times with `sessions/day1` ... `sessions/day5`;
  each day reads the files the previous day's Back End wrote. Day 1 reads `initial_data/`.
- `runs/week_final/end_of_day/` has the accounts, games and collection files after each day.

If the scripts were downloaded without their execute permission, run
`chmod +x integration/*.sh frontend/phase3/*.sh` once, or start them with `bash`.
