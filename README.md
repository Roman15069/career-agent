# Career Agent

**A local workspace for discovering jobs, checking evidence, and understanding every screening decision.**

Career Agent turns normalized job records into a searchable, self-contained HTML report, CSV export and SQLite snapshot. It uses explicit rules rather than a language model: missing facts stay visible instead of becoming invented matches.

**Early alpha · Python 3.11+ · Windows / Linux / macOS · No runtime dependencies · No paid API keys**

![Career Agent showing fictional demonstration jobs](docs/images/demo-desktop.jpg)

## Try the offline demo

Install [Python 3.11 or later](https://www.python.org/downloads/) and Git. From a terminal:

```sh
git clone https://github.com/Roman15069/career-agent.git
cd career-agent
python -m venv .venv
```

Windows PowerShell (activation and execution-policy changes are unnecessary):

```powershell
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m career_agent demo
Start-Process .\runs\demo\index.html
```

Linux / macOS:

```sh
.venv/bin/python -m pip install .
.venv/bin/python -m career_agent demo
# Open runs/demo/index.html in your browser.
```

The demo makes **zero network requests**. Its 12 companies and vacancies are fictional, including the verification evidence. The example links use `example.org`. Demo counts are test outcomes, **not job opportunities, users, successful placements or measured accuracy**. A repeated run needs a new output name, for example `demo --output runs/demo-2`; existing folders are never overwritten. For a no-install preview after cloning or downloading the repository, open the bundled [fictional HTML demo](examples/demo.html) in your browser.

Installation may download the setuptools build tool from PyPI. Runtime operation requires only Python's standard library and a modern browser. No Codex, Ruflo, account or LLM subscription is needed to run the app. The installed console command is `career-agent`; the Python package is `career_agent` and the distribution name is `career-agent-local`. This repository has not been published to PyPI.

## What works

- Four built-in tracks: Applied AI Research, B2B Lead Research, AI Workflow / Automation, and Market & Competitive Intelligence.
- Configurable country, country aliases, optional UTC offset, salary currency, net/gross basis, monthly salary thresholds, freshness and verification windows.
- Explainable `qualified`, `review`, and `excluded` decisions with stable reason codes. The interface calls qualified results **“Meets recorded rules”**, not “verified job offers.”
- Conservative checks for remote work, geography, archived/expired listings, fixed salary, mandatory coding, cold sales, and missing evidence.
- Exact deduplication by source identity and canonical listing/application URL, retaining source origins. Similar titles are flagged, not automatically merged.
- Local report filtering by track, decision, date window and text; expandable evidence and descriptions; CSV export; SQLite persistence per run.
- Opt-in, bounded discovery from three public feeds: Remotive, Arbeitnow and Jobicy. Provider conditions apply; see [source policy](docs/sources.md).
- Import of normalized JSON, so a separate authorized discovery tool can supply records without modifying the screening engine.

## Screen your own records

Copy `examples/profile.example.json` to `profile.local.json` and edit it. The sample profile is an arbitrary demonstration, not a salary or country recommendation. The four track definitions are built in; other professions require code changes and tests.

```powershell
.\.venv\Scripts\python.exe -m career_agent screen --input examples/jobs.example.json --profile profile.local.json --output runs/my-first-review
```

For cross-currency salaries, provide an up-to-date reference with `--fx fx.local.json` using [the FX example](examples/fx.example.json). Rates mean **one unit of source currency = N units of base currency**. The tool never estimates tax or assumes annual pay means 12 guaranteed monthly payments. Review the [data contract](docs/data-contract.md) before importing records.

## Fetch public listings (explicit opt-in)

Read [provider terms and limitations](docs/sources.md) first. For personal/local use:

```powershell
.\.venv\Scripts\python.exe -m career_agent fetch --source jobicy --profile profile.local.json --output runs/jobicy-01 --accept-source-terms
```

Choose `jobicy`, `remotive` or `arbeitnow`. Each command makes at most **one GET**, with a 20-second socket timeout and an 8 MiB response limit, without redirects, authentication or automatic retries. This is a bounded socket operation, not a strict whole-run deadline. A six-hour per-source cooldown is recorded beside output folders; use the same output parent and do not bypass it. No pagination, scheduler, vacancy-page crawler or background server is started. A feed response does **not** independently verify that a job is still open. Salary and eligibility gaps normally leave live jobs in review.

## Deliberate limits

- This is a **rule-based research assistant**, not an autonomous multi-LLM system. Codex assisted development; Codex is not invoked at runtime.
- There is no resume upload, application submission, messaging, account OAuth, cloud sync or employer contact automation.
- There is no HeadHunter, LinkedIn, Glassdoor, paid enrichment, Ruflo/MCP runtime integration or comprehensive global search in this release.
- The private prototype experimented with more feeds and employer boards. Those are **not claimed as supported integrations here**; see [the migration audit](docs/audit.md).
- Regex rules can miss nuanced language and produce false positives. “Remote” does not prove cross-border employment permission. Work authorization, tax treatment, benefits, candidate experience and daylight-saving effects need human review.
- JSON and SQLite are ordinary unencrypted local files. Reports contain whatever you import. Do not publish private reports or serve them publicly.

## Development and verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node --test tests/ui.test.cjs
```

Node.js 20+ is only needed for JavaScript unit tests. Use editable installation (`pip install -e .`) when developing; reinstall after source changes when using `pip install .`. Normal tests are offline and do not contact providers. See [testing evidence](docs/testing.md), [architecture](docs/architecture.md), [privacy](docs/privacy.md), and [contribution guide](CONTRIBUTING.md).

## Project status and open-source program

This is the first standalone public release, derived from a local Career Agent v2 prototype. There is no verified external adoption or production-accuracy benchmark yet. No usage telemetry is collected. Publication does not imply OpenAI sponsorship or acceptance into Codex for Open Source; that program reviews applications separately. An application has not been submitted by this project preparation workflow.

## License

[MIT](LICENSE) applies to the project code, documentation and original fictional fixtures. Provider job content has separate rights and terms and is not bundled in this repository. See [provenance and license review](docs/provenance.md).
