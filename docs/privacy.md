# Privacy and security model

- The offline demo and `screen` command have no network path. Only an explicit `fetch` command makes an allowlisted public GET.
- No account, API key, resume, cookies, browser session, telemetry, analytics, external font, CDN or LLM service is required.
- There is no daemon, scheduler, login autostart, web server, application submission or outbound messaging implementation.
- Output is ordinary unencrypted HTML, CSV, JSON and SQLite. Keep private outputs on trusted storage. Imported text and extra fields are preserved; review them before sharing.
- The HTML payload escapes script delimiters. Visible vacancy data is inserted through `textContent`; links accept only HTTP(S) without embedded credentials. CSP denies network connections and remote resources. CSV formulas are escaped in both exports.
- Existing output directories are refused. Run folders, environment files, credentials patterns and local profiles are ignored by Git. `.gitignore` is a convenience, not a secret scanner or a permission boundary.
- Live feeds are untrusted input. Response sizes and socket timeouts are bounded; redirects and arbitrary vacancy URL fetches are disabled. There is no sandbox against a malicious local user who changes the source code or files.
- No assertion is made that a heuristic rules engine establishes legal employment eligibility, tax liability, employer legitimacy or information accuracy. Check original employers before acting.

For public contributions, use fictional fixtures and never attach real resumes, raw API responses or private HTML reports. See `SECURITY.md` for reporting guidance.
