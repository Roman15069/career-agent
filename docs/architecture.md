# Architecture

```text
Explicit CLI command
    |
    +-- fictional demo (offline)
    +-- normalized JSON import (offline)
    +-- opt-in fixed public GET endpoint (one feed page)
    |
Validation -> canonical identities -> exact deduplication -> screening rules
    |
    +-- results.json (explanations and source origins)
    +-- jobs.sqlite (transactional identity-aware snapshot)
    +-- jobs.csv (spreadsheet-safe text)
    +-- index.html (embedded data, CSS and JS; no server required)
```

`core.py` owns normalization helpers, four track heuristics and exact identity storage. `profile.py` validates policy. `screening.py` produces deterministic decisions without network access. `sources.py` contains only fixed read-only feeds. `cli.py` coordinates one finite run. The dashboard is a static report; its filters and CSV download work in the browser without a backend.

An exclusion takes precedence over review issues. Otherwise, any unresolved issue prevents qualification. A score controls display order, not eligibility; it is not a statistical fit probability. Successful feed retrieval is recorded separately from per-job availability evidence.

Each run has its own output directory and SQLite snapshot. `JobStore` supports identity-aware updates when embedded in another application; the CLI does not yet maintain a persistent cross-run inbox or user annotations. JSON import is the current integration boundary for future specialized agents. Future adapters should produce the documented contract and preserve provenance; paid tools, write actions and schedules must remain separate opt-ins.

The tool can be maintained with Codex or invoked from an authorized orchestrator, including Ruflo, as a bounded CLI step. There is no tested Ruflo adapter, built-in LLM execution or agent-to-agent messaging in this release. HTTP concurrency in the private prototype was not evidence of independent AI agents.
