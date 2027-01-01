# Contributing

This is an early alpha. Reproducible bug reports, clearer rule explanations, accessibility fixes and source adapters backed by official terms are welcome. There is no contributor count or adoption claim beyond the public repository's actual history.

1. Fork and clone the repository; create a Python 3.11+ virtual environment.
2. Run `python -m pip install -e .` inside it.
3. Run `python -m unittest discover -s tests -v` and `node --test tests/ui.test.cjs` (Node 20+).
4. Use only fictional fixtures. Tests must not contact providers or send applications.
5. Explain the user-visible change, relevant tradeoffs and validation in a pull request.

Add source adapters only after official access/attribution review. Preserve unknown values and source evidence. Do not infer net pay, cross-border permission or availability from missing fields. Keep network operations explicit and bounded. Never add resumes, credentials, raw job feeds, generated run directories or client data to Git.

Contributions must be yours to contribute under the MIT license. Preserve notices for any compatible third-party material and document provenance. New runtime dependencies need a reason and a license review.
