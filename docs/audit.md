# Prototype audit and public-release scope

The private Career Agent v2 was a standard-library Python pipeline with deterministic rules and a generated local HTML dashboard. It was not an autonomous LLM agent. An isolated copy ran 95 Python test methods: 94 passed and one captured-data test was skipped; network access was blocked for that audit. No original source or dataset was executed in place.

Important findings addressed in this separate release:

1. Country and UTC checks were tied to one personal location even when configuration appeared generic. Public policy now uses a configurable country, aliases and optional UTC offset.
2. Salary comparisons and explanations were tied to one currency and threshold. The public engine uses explicit configurable currency and tax basis with dated, positive FX references.
3. Missing source IDs could share an identity alias and incorrectly merge unrelated jobs. Empty IDs no longer create shared aliases; missing identity fails clearly.
4. A successful feed response could imply verified availability. Public adapters mark feed discovery as unverified, leaving jobs in review until trusted evidence is supplied.
5. Verification timestamps could be absent or future-dated without an issue. Both cases now require review.
6. The old dashboard embedded personal preferences and real job records. Public UI, examples and screenshots use only fictional records and a generic example profile.
7. Build/install guidance and licenses were missing from the isolated prototype. This release adds packaging, MIT licensing, provenance review, offline tests and CI configuration.

## Source coverage migration

The prototype had experimental Himalayas/GREADY discovery, RemoteOK, We Work Remotely RSS, Hacker News job items, and company-specific Greenhouse/Lever/Ashby boards, in addition to the three feeds retained here. Employer-specific boards did not mean whole-platform search. Those experimental integrations are not shipped as supported adapters in 0.1.0: their country assumptions, board selection, evidence and source terms need independent portable implementations and tests. There is no claim of 10+ working public integrations in this release.

The original personal audit dataset, source caches, stored job counts, local desktop launcher, private reports and settings are excluded. The public release is not a replacement installed over the private tool. Features not included in this standalone release are documented rather than represented as working.

## Remaining limitations

No live end-to-end qualified-job benchmark, independently validated screening precision/recall, production deployment or external-user study has been completed. Tests establish behavior on explicit fixtures and observed provider responses; they do not establish employment outcomes. Windows was tested locally; Linux is covered by the supplied CI configuration once run. macOS is expected to support the standard-library design but was not locally tested.
