"""Conservative deterministic rules: unknown evidence requires human review."""
import re
from .core import dt, number, plain, strong_url, tracks_for, _nonnegated_match
from .profile import validate_profile

def qualify(job, profile, fx, now):
    p = validate_profile(profile)
    issues, exclusions = [], []
    def add(code, message, evidence=None, reject=False):
        (exclusions if reject else issues).append(dict(code=code, message=message, evidence=evidence))
    title = plain(job.get('title'))
    text = (title + '. ' + plain(job.get('description'))).lower()
    tracks = tracks_for(job)
    if not tracks:
        add('role_mismatch', 'No supported research or workflow role identified.', title, True)
    if job.get('synthetic'):
        add('synthetic', 'Synthetic input cannot establish a real job opportunity.')
    if not strong_url(job.get('source_url')):
        add('direct_link_missing', 'A direct listing URL is required.')
    patterns = [
        ('cold_sales', r'cold (?:calls?|calling|outreach|email(?:ing|s)?)|outbound (?:sales|prospecting)|холодн\w*.{0,15}(?:продаж|звон|рассыл)', 'Cold sales or outbound prospecting is required.'),
        ('unpaid', r'unpaid (?:internship|role|position)|без оплаты|неоплачиваем.{0,15}стажиров', 'The position is unpaid.'),
        ('no_fixed_guarantee', r'no guaranteed (?:hours|assignments|work)|(?:hours|ongoing assignments) are not guaranteed', 'A guaranteed fixed income is not offered.'),
        ('programming_required', r'(?:write|develop|maintain|implement).{0,35}(?:python|javascript|typescript|production code|codebases?|software)|\bwrite code\b|(?:build|design).{0,50}coding tasks|(?:coding|programming).{0,12}(?:is )?(?:required|mandatory)|(?:strong|excellent|advanced|expert[- ]level).{0,20}coding skills|strong python programming skills for writing|писать.{0,15}код|разрабатыва.{0,35}(?:python|javascript|программ)|самостоятельн.{0,20}программ|программирован.{0,20}обязател|обязател.{0,25}(?:python|javascript)', 'Independent software programming is required.'),
        ('talent_pool', r'no immediate project|for pooling purposes|talent pool.{0,35}(?:only|future)|application to join the network and be eligible for roles as they arise', 'A talent pool is not a current vacancy.'),
    ]
    for code, pattern, message in patterns:
        found = _nonnegated_match(pattern, text)
        if found: add(code, message, found, True)
    if not any(r['code'] == 'cold_sales' for r in exclusions) and re.search(r'outreach|prospecting|телефонн.{0,15}продаж', text) and re.search(r'calls?|phone|звон', text):
        add('outreach_unclear', 'Calling or prospecting is mentioned; check whether cold sales are required.')
    if re.search(r'hands.on engineering.{0,10}\(30%\)', text) and re.search(r'deep proficiency in python|python required', text):
        if not any(r['code'] == 'programming_required' for r in exclusions):
            add('programming_required', 'Hands-on engineering with mandatory Python is required.', reject=True)
    if re.search(r'^(?:digital |growth |performance )?(?:marketing manager|marketing specialist)$', title.lower()):
        add('generic_marketing', 'General marketing is outside the supported roles.', title, True)
    if re.search(r'(?:backend|frontend|full[- ]stack|software) (?:engineer|developer)', title.lower()) and not re.search(r'no[- ]code|low[- ]code', title.lower()):
        add('coding_role_title', 'The title describes a software development role.', title, True)
    if re.search(r'\bpython\b|\bjavascript\b|\btypescript\b', text) and not re.search(r'no coding required|programming is not required|без программирован', text):
        if not any(r['code'] == 'programming_required' for r in exclusions):
            add('coding_unclear', 'A programming language is mentioned; mandatory coding is unclear.')
    if job.get('remote') is False: add('not_fully_remote', 'The role is not fully remote.', reject=True)
    elif job.get('remote') is not True: add('remote_unknown', 'Full remote work is not confirmed.')

    aliases = {p['country'].strip().casefold(), *(x.strip().casefold() for x in p['country_aliases'])}
    countries = job.get('allowed_countries')
    if countries is None:
        add('country_unknown', 'Permission to work from the configured country is unconfirmed.', p['country'])
    elif countries and not aliases.intersection(str(c).strip().casefold() for c in countries) and not any(str(c).casefold() in ('worldwide', 'anywhere', 'global') for c in countries):
        add('country_excluded', 'The configured country is outside the stated eligibility list.', countries, True)
    # An empty explicit list means worldwide; null means unknown. Complex regions remain unknown.
    required = re.search(r'(?:must|only|required to).{0,20}(?:be )?(?:based|reside|located) (?:in )?([^.;\n]{1,80})|required location:\s*([^.;\n]{1,80})', text)
    only = re.search(r'\b(united states|usa|us|united kingdom|uk|canada|germany|australia|russia)[- ]only\b', text)
    if required or only:
        restriction = (next((s for s in required.groups() if s), '') if required else only[1]).strip()
        groups = [ {'us', 'usa', 'united states'}, {'uk', 'united kingdom'}, {'ca', 'canada'}, {'de', 'germany'}, {'au', 'australia'}, {'ru', 'russia'} ]
        target = set(aliases)
        for g in groups:
            if g & aliases: target |= g
        if not any(re.search(r'(?<!\w)' + re.escape(a) + r'(?!\w)', restriction) for a in target):
            # Broad/ambiguous clauses cannot be safely resolved by a keyword match.
            known = any(re.fullmatch(re.escape(c), restriction) for g in groups for c in g)
            add('text_location_conflict' if known else 'text_location_unclear', 'Check the explicit residency clause against the target country.', restriction, known)
    zones = job.get('timezone_offsets')
    if zones:
        if p['utc_offset'] is None: add('timezone_unknown', 'A UTC restriction exists; configure an offset and check daylight saving time.')
        elif p['utc_offset'] not in zones: add('timezone_excluded', 'The configured UTC offset is not eligible.', zones, True)
    if job.get('source_status_conflict'): add('source_status_conflict', 'Sources disagree about availability.')
    elif job.get('active') is False: add('archived', 'The source explicitly marks this listing inactive.', reject=True)
    elif job.get('active') is not True or job.get('availability_verified') is not True:
        add('availability_unconfirmed', 'A feed listing alone does not verify that the job is still open.')
    if job.get('availability_verified') is True:
        checked = dt(job.get('checked_at'))
        if not checked or not 0 <= (now - checked).total_seconds() <= p['verification_max_hours'] * 3600:
            add('availability_stale', 'Availability evidence is missing, future-dated or too old.')
    expiry = dt(job.get('expires_at'))
    if expiry and expiry <= now: add('expired', 'The stated closing date has passed.', reject=True)
    published = dt(job.get('published_at'))
    age, band = None, 'unknown'
    if not published: add('date_missing', 'Publication date is missing.')
    else:
        age = (now - published).total_seconds() / 86400
        if age < 0: add('future_date', 'Publication date is in the future.')
        elif age > p['max_days']: add('too_old', f"Publication is older than {p['max_days']} days.", reject=True)
        else: band = 'priority' if age <= p['priority_days'] else 'recent'
        if job.get('date_kind') != 'publication': add('publication_unconfirmed', 'The timestamp may be an update rather than first publication.')

    minimum, maximum = number(job.get('salary_min')), number(job.get('salary_max'))
    monthly = None
    if minimum is None: add('salary_floor_unknown', 'A guaranteed lower salary bound is missing.')
    if minimum is not None and maximum is not None and minimum > maximum:
        add('invalid_salary_range', 'The salary range is reversed.'); minimum = maximum = None
    basis_ok = job.get('tax_basis') == p['tax_basis']
    if not basis_ok: add('tax_basis_unconfirmed', f"The salary is not confirmed as {p['tax_basis']}; taxes are never estimated.")
    fixed = job.get('fixed_base') is True
    if not fixed: add('fixed_base_unknown', 'Guaranteed fixed base salary is unconfirmed.')
    divisor = {'monthly': 1, 'month': 1, 'annual': 12, 'yearly': 12, 'year': 12}.get(job.get('salary_period'))
    schedule = divisor != 12 or job.get('payments_per_year') == 12
    if divisor is None: add('salary_period_unconfirmed', 'Monthly fixed salary cannot be inferred from this pay period.')
    if not schedule: add('monthly_payment_schedule_unknown', 'Annual pay / 12 is not proof of 12 equal monthly payments.')
    currency = str(job.get('currency') or '').upper()
    fx = fx or {}
    rate = 1 if currency == p['currency'] else number(fx.get('rates', {}).get(currency)) if fx.get('base_currency') == p['currency'] else None
    if rate is None or rate <= 0: rate = None; add('currency_unknown', 'A positive FX rate into the profile currency is missing.', currency)
    if currency != p['currency'] and rate:
        fx_date = dt(fx.get('date'))
        if not fx_date or not 0 <= (now - fx_date).total_seconds() <= p['fx_max_age_days'] * 86400:
            rate = None; add('fx_stale', 'The FX reference is missing, future-dated or too old.')
    if rate and divisor and schedule and basis_ok and fixed:
        monthly = round(minimum * rate / divisor, 2) if minimum is not None else None
        upper = maximum * rate / divisor if maximum is not None else monthly
        if upper is not None and upper < p['minimum_monthly']:
            add('salary_below_floor', f"The stated range is below {p['minimum_monthly']:g} {p['currency']} / month ({p['tax_basis']}).", reject=True)
        elif monthly is not None and monthly < p['minimum_monthly']:
            add('salary_range_crosses_floor', 'The lower guaranteed amount does not meet the configured floor.')
    if job.get('description_complete') is not True: add('description_incomplete', 'A complete description is needed to assess disqualifying duties.')
    status = 'excluded' if exclusions else 'review' if issues else 'qualified'
    score = (35 if band == 'priority' else 15 if band == 'recent' else 0) + min(20, len(tracks)*10)
    if monthly is not None: score += 30 if monthly >= p['strong_monthly'] else 20 if monthly >= p['preferred_monthly'] else 10 if monthly >= p['minimum_monthly'] else 0
    return dict(status=status, tracks=tracks, reasons=exclusions + issues, freshness_band=band,
                source_date_age_days=round(age, 3) if age is not None else None,
                monthly_base=monthly, currency=p['currency'], tax_basis=p['tax_basis'], score=score,
                checked_at=now.isoformat(), candidate_experience_match='not_evaluated_no_cv')
