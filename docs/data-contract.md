# Normalized job input

`screen --input FILE` accepts a JSON array of up to 10,000 objects, bounded to 16 MiB. See `examples/jobs.example.json`. Unknown fields are retained in output: do not include resumes, contact details, secrets or client records.

| Field | Meaning |
| --- | --- |
| source, source_id | Stable source name and string identifier. A strong direct URL may substitute for a missing identity. |
| title, company, description | Plain text; imported HTML is treated as text for display. Title is required. |
| source_url | Direct HTTP(S) listing URL. Credentials and executable URL schemes are rejected. |
| application_url, original_url | Optional direct identity aliases. Only use URLs identifying the same vacancy, not a shared generic application form. |
| published_at, date_kind | ISO 8601 date / Unix seconds; `publication` means first publication is known. Updated or unknown dates require review. |
| remote | `true`, `false` or `null` for unknown. |
| allowed_countries | Explicit country names or configured aliases; `[]` means explicitly worldwide, `null` means unconfirmed. Do not encode broad ambiguous regions as country lists. |
| timezone_offsets | Optional list of allowed UTC offsets. Human review must account for DST and actual schedule. |
| active, availability_verified | Explicit source activity and trusted availability evidence. A feed HTTP 200 is insufficient. |
| checked_at, availability_method | Evidence timestamp and readable method. Future, missing and stale timestamps require review. |
| expires_at | Optional source closing date. Expired listings are excluded. |
| salary_min, salary_max | Guaranteed fixed base range only, excluding commissions and bonuses. Missing minimum requires review. |
| currency, salary_period | Three-letter currency; `monthly`, `month`, `annual`, `yearly`, or `year`. Unsupported/hourly periods require review. |
| tax_basis, fixed_base | `net` / `gross` / `unknown` and a boolean fixed-base confirmation. No implicit tax conversion. |
| payments_per_year | Annual salaries require explicit `12` to evaluate equal monthly fixed installments. |
| description_complete | Must be true to rule out excluded duties confidently. |
| synthetic | If true, the record cannot establish a real qualified opportunity. |

The bundled demo uses `is_demo: true` with fictional evidence and a prominent report-wide banner. Its rule outcomes are a simulation. Never treat those rows as real openings or remove the demo label to imply real results.

Profiles accept exactly the keys shown in `profile.example.json`. Supported track definitions remain built in. All money comparisons are in the profile currency and specified tax basis. FX JSON requires `base_currency`, `date`, `rates`, and preferably `source`; the bundled FX rates are illustrative, not live financial data.
