# Source access policy

Reviewed against official documentation on 2027-01-01. Terms can change. No provider data is checked into this repository. The demo has no provider content. Live output is for local review; publication of the code does not grant ownership of job descriptions.

| Provider | Access implemented | Conditions and limits |
| --- | --- | --- |
| [Remotive](https://remotive.com/remote-jobs/api) | Public no-key JSON, first 100 requested listings | Keep Remotive attribution and listing links. Public listings are delayed; do not redistribute to third-party job boards or gate listings to collect signups. Consult the provider before uses outside its public terms. |
| [Arbeitnow](https://www.arbeitnow.com/blog/job-board-api) | Public no-key JSON, first page | The documented free API is suitable for experiments; the provider requests a separate arrangement for commercial use. This project does not obtain that arrangement for you. Remote does not prove location eligibility. |
| [Jobicy](https://jobicy.com/jobs-rss-feed) | Public no-key JSON, up to 100 on first page | Keep Jobicy attribution and free listing URLs. No commercial API key or paid direct ATS links are used. Feed coverage is limited to the provider's discovery window; disappearance is not proof of closure. |

The local client is deliberately more conservative than provider throughput limits: one GET per explicit fetch command, no redirects, no crawling, no pagination, no automatic retry, six-hour per-source cooldown in the output parent. Do not change output parents to evade the cooldown. HTTP 403/429 stops the command; no bypass or proxy rotation is provided. A failed attempt also records the cooldown.

Source labels and direct listing links are preserved in HTML, JSON and CSV. The app never follows an application link automatically. Feed membership is discovery evidence, not independent confirmation of employer availability. Automated per-job detail/status verification is not implemented in this public release.

Other public and private APIs, ATS boards, RSS feeds and MCP services can be added after separate terms/schema reviews and offline tests. A public endpoint is not a blanket scraping license. HeadHunter OAuth, LinkedIn access and other authenticated job platforms are not part of this release.
