# Code provenance and licensing review

Review date: 2027-01-01. This first public release is a separate, sanitized derivation of the maintainer's local Career Agent v2 prototype. The original working directory and history are not imported into the public Git repository.

The review covered local Python modules, JavaScript, CSS, configuration, tests and bundled assets. The public screening package retains independent Career Agent identity/storage/track logic and adds portable policy handling, new adapters, an English interface and new tests. Codex assisted code and documentation preparation. No Sellbird source, client project code, commercial SDK, external UI component, font, logo, resume or third-party job dataset is included.

| Component | Public license / status |
| --- | --- |
| Project Python/JS/CSS/HTML, docs and fictional fixtures | MIT, copyright Roman15069 |
| UI screenshots | Original captures of this project's fictional demo, MIT |
| Runtime dependencies | None beyond Python standard library; Python is not redistributed |
| Build tool | setuptools >=77, external build dependency (MIT); not vendored |
| Test tools | Python unittest and Node built-in test runner; interpreters are not redistributed |
| CI actions | Official checkout / setup-python actions referenced by immutable commit; not vendored |
| Provider job content | Not bundled; separate provider/employer rights and access conditions |

No conflicting third-party license notices or vendored dependencies were found in the reviewed project files. This is a repository-level provenance review, not proof that every generated expression is globally unique or a substitute for legal advice. Future contributions must be original or accompanied by compatible license and attribution information.

References: [MIT license text](https://opensource.org/license/mit), [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository), [OpenAI terms on output](https://openai.com/policies/terms-of-use/). Ownership of model output between a user and OpenAI does not remove third-party rights.
