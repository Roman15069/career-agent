# Release verification

Local release review: 2027-01-01. Results below describe observed checks, not production accuracy or user adoption.

| Check | Observed result |
| --- | --- |
| Private prototype audit, isolated copy with network blocked | 95 Python test methods run: 94 passed, one captured-data integration test skipped |
| Public package unit/integration suite | 35 Python test methods passed, including parameterized policy boundaries |
| Browser-independent JavaScript tests | 5 Node built-in tests passed |
| Clean virtual environment | Wheel built and installed; import resolved to the environment's site-packages rather than source tree |
| Installed CLI | Offline demo and normalized JSON import created HTML, CSV, JSON and SQLite output |
| Demo outcomes | 12 fictional records: 2 meet recorded rules, 4 need clarification, 6 excluded |
| Browser UI | Four track counts 3 / 2 / 2 / 5, status review count 4, evidence disclosure, empty search state, reset and CSV download checked |
| Browser CSV | 13 rows including header; source listing links retained |
| Browser console | No error entries observed during the tested workflow |
| Public feed smoke check | One GET each: Remotive 9 normalized rows, Arbeitnow 300, Jobicy 100; all marked unverified availability |

The live smoke check did not retain or publish raw provider responses and did not send applications. Provider availability and listing counts will change. The three adapters are discovery feeds; automatic per-vacancy status verification remains unimplemented.

Security regression cases cover inline script termination, executable/credential-bearing URLs, spreadsheet formulas, missing source IDs, conflicting source status, stale/future/missing verification, invalid FX, import types, demo label retention, output overwrite refusal, redirect refusal, response size and no automatic retry after 429.

Browser screenshots are original captures of this fictional demo: [overview](images/demo-desktop.jpg) and [decision evidence](images/demo-evidence.jpg). They contain no real vacancies or personal account UI.

## Reproduce

```sh
python -m pip install .
python -m unittest discover -s tests -v
node --test tests/ui.test.cjs
python -m career_agent demo --output runs/test-demo
# After staging the standalone public repository:
python tools/check_publication.py
```

Open the generated `index.html`, choose each research track, filter decisions, search for a fictional employer, expand a decision and export CSV. The test suite is offline and uses temporary directories. Live feed checks are deliberately excluded from CI.

Local validation used Windows 11, Python 3.13 and Node.js. The workflow specifies Windows/Linux with Python 3.11/3.13. CI is only a verified result after GitHub reports a successful run; a workflow file alone is not evidence of a pass. macOS and long-running or high-volume use have not been tested.
