"""Three opt-in public feed adapters; no scraping, credentials or pagination."""
import json
import re
import urllib.error
import urllib.request
from .core import canonical_url, dt, number, plain, detect_tax

ENDPOINTS = {
    'remotive': 'https://remotive.com/api/remote-jobs?limit=100',
    'arbeitnow': 'https://www.arbeitnow.com/api/job-board-api',
    'jobicy': 'https://jobicy.com/api/jobs?count=100',
}
MAX_BYTES = 8 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch(source, opener=None):
    """One bounded GET. Never retry 403/429, follow redirects or fetch job URLs."""
    if source not in ENDPOINTS: raise ValueError('Unsupported source')
    req = urllib.request.Request(ENDPOINTS[source], headers={
        'User-Agent': 'CareerAgent/0.1 (+https://github.com/Roman15069/career-agent)',
        'Accept': 'application/json',
    })
    opener = opener or urllib.request.build_opener(NoRedirect())
    with opener.open(req, timeout=20) as response:
        if response.status != 200: raise ValueError('Feed did not return HTTP 200')
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES: raise ValueError('Feed exceeds the 8 MiB limit')
        return json.loads(body)

def countries(label):
    text = str(label or '').strip()
    if text.lower() in ('worldwide', 'anywhere', 'global'): return []
    aliases = {'usa': 'United States', 'us': 'United States', 'uk': 'United Kingdom', 'canada': 'Canada', 'germany': 'Germany', 'australia': 'Australia', 'united states': 'United States', 'united kingdom': 'United Kingdom'}
    return [aliases[text.lower()]] if text.lower() in aliases else None

def normalize(source, payload, now):
    key = {'remotive': 'jobs', 'arbeitnow': 'data', 'jobicy': 'jobs'}.get(source)
    if not key or not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise ValueError('Unexpected source schema')
    result = []
    for raw in payload[key]:
        if not isinstance(raw, dict): raise ValueError('Source rows must be objects')
        title = raw.get('title') if source != 'jobicy' else raw.get('jobTitle')
        url = canonical_url(raw.get('url'))
        if not title or not url: continue
        description = plain(raw.get('description') if source != 'jobicy' else raw.get('jobDescription'))
        published = raw.get({'remotive': 'publication_date', 'arbeitnow': 'created_at', 'jobicy': 'pubDate'}[source])
        date = dt(published)
        location = raw.get({'remotive': 'candidate_required_location', 'arbeitnow': 'location', 'jobicy': 'jobGeo'}[source])
        row = dict(source=source, source_id=str(raw.get('id') or raw.get('slug') or url),
                   source_url=url, application_url=url, title=plain(title),
                   company=plain(raw.get('company_name') or raw.get('companyName')),
                   description=description, description_complete=bool(description),
                   published_at=date.isoformat() if date else None, date_kind='publication',
                   remote=raw.get('remote') if source == 'arbeitnow' else True,
                   allowed_countries=countries(location), location_label=plain(location),
                   timezone_offsets=None, active=None, availability_verified=False, checked_at=None,
                   availability_method='listing_seen_not_independently_verified',
                   fetched_at=now.isoformat(), salary_min=None, salary_max=None, currency='',
                   salary_period=None, tax_basis=detect_tax(description), fixed_base=None,
                   salary_text=plain(raw.get('salary')), origins=[])
        if source == 'jobicy':
            row.update(salary_min=number(raw.get('salaryMin')), salary_max=number(raw.get('salaryMax')),
                       currency=str(raw.get('salaryCurrency') or '').upper(), salary_period=str(raw.get('salaryPeriod') or '').lower())
        # Even an apparently explicit phrase needs human confirmation of guaranteed base.
        result.append(row)
    return result
