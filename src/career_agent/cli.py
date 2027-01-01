"""Offline by default; every live request requires an explicit fetch command."""
import argparse
import csv
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from . import __version__
from .core import canonical_url, deduplicate, JobStore
from .profile import DEFAULT_PROFILE, validate_profile
from .screening import qualify
from .dashboard import render
from .sources import ENDPOINTS, fetch, normalize

def load(path):
    if Path(path).stat().st_size > 16 * 1024 * 1024: raise ValueError('Input exceeds 16 MiB')
    return json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=lambda v: (_ for _ in ()).throw(ValueError('Non-finite JSON number: ' + v)))

def validate_jobs(rows):
    if not isinstance(rows, list) or len(rows) > 10000: raise ValueError('Expected an array of up to 10000 normalized jobs')
    for row in rows:
        if not isinstance(row, dict): raise ValueError('Each job must be an object')
        for key in ('title', 'company', 'source', 'source_id', 'description', 'source_url', 'application_url', 'original_url', 'salary_period', 'currency', 'tax_basis'):
            if row.get(key) is not None and not isinstance(row[key], str): raise ValueError(key + ' must be a string or null')
        if not row.get('title'): raise ValueError('Each job needs a title')
        if not row.get('source'): raise ValueError('Each job needs a nonempty source name')
        for key in ('source_url', 'application_url', 'original_url'):
            if row.get(key) and not canonical_url(row[key]): raise ValueError('Unsafe or credential-bearing URL in ' + key)
        for key in ('allowed_countries', 'timezone_offsets'):
            value = row.get(key)
            if value is not None and (not isinstance(value, list) or any(isinstance(x, (dict, list, bool)) for x in value)):
                raise ValueError(key + ' must be a scalar list or null')
    return rows

def csv_safe(value):
    text = str(value if value is not None else '')
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) or text.startswith(('\t', '\r', '\n')) else text

def write_run(rows, profile, fx, now, output, demo=False):
    profile = validate_profile(profile)
    rows = deduplicate(validate_jobs(rows))
    demo_flags = {row.get('is_demo') is True for row in rows}
    if len(demo_flags) > 1:
        raise ValueError('Do not mix fictional demo records and real records')
    demo = demo or demo_flags == {True}
    for row in rows: row['decision'] = qualify(row, profile, fx, now)
    rows.sort(key=lambda j: (-j['decision']['score'], j['title']))
    counts = {k: sum(j['decision']['status'] == k for j in rows) for k in ('qualified', 'review', 'excluded')}
    payload = dict(version=__version__, generated_at=now.isoformat(), demo=demo, profile=profile, counts=counts, jobs=rows)
    # Refuse existing directories, including the working project. Do not overwrite results.
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'results.json').write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    (output / 'index.html').write_text(render(payload), encoding='utf-8')
    with JobStore(output / 'jobs.sqlite') as store: store.save(now.isoformat(), rows)
    with (output / 'jobs.csv').open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['Title', 'Company', 'Status', 'Tracks', 'Monthly base', 'Currency', 'Tax basis', 'Source', 'Listing URL', 'Reasons'])
        for row in rows:
            d = row['decision']
            writer.writerow([csv_safe(x) for x in (row['title'], row.get('company'), d['status'], '; '.join(d['tracks']), d['monthly_base'], d['currency'], d['tax_basis'], row['source'], row.get('source_url'), '; '.join(r['message'] for r in d['reasons']))])
    return payload

def demo_rows(now):
    """Fictional fixtures generated at the supplied reference time, never live leads."""
    from datetime import timedelta
    base = dict(source='demo', company='Example Research Studio', description='Research competitors and produce evidence-based reports. No coding required. No cold calls.', description_complete=True,
                source_id='1', source_url='https://example.org/jobs/1', application_url='https://example.org/jobs/1', title='Market Research Specialist',
                remote=True, allowed_countries=['Canada'], timezone_offsets=None, active=True, availability_verified=True, checked_at=now.isoformat(), availability_method='fictional_demo_evidence',
                published_at=(now-timedelta(days=2)).isoformat(), date_kind='publication', salary_min=4200, salary_max=5000, currency='USD', salary_period='monthly', tax_basis='gross', fixed_base=True, is_demo=True, origins=[])
    changes = [
        {}, {'title':'Applied AI Research Specialist','company':'Example Evaluation Lab','description':'Evaluate AI model outputs and research quality. No coding required. No cold calls.'},
        {'title':'B2B Lead Research Specialist','company':'Example Prospect Studio','description':'Research B2B accounts and verify public company facts. No coding required. No cold calls.','salary_min':None,'salary_max':None},
        {'title':'AI Workflow / Automation Specialist','company':'Example Workflow Lab','description':'Build no-code business workflows with n8n. No coding required. No cold calls.','allowed_countries':None},
        {'title':'Market Intelligence Specialist','company':'Example Insights Studio','salary_min':2000,'salary_max':2500},
        {'title':'Applied AI Research Specialist','company':'Example Code Lab','description':'Research AI and write production code in Python.'},
        {'title':'B2B Lead Research Specialist','company':'Example Sales Studio','description':'Prospect research and cold calls to potential customers.'},
        {'title':'AI Workflow Automation Specialist','company':'Example Remote Lab','description':'Design no-code business workflows. No coding required.','allowed_countries':['United States']},
        {'title':'Competitive Intelligence Specialist','company':'Example Archive Studio','active':False},
        {'title':'Market Research Specialist','company':'Example Date Studio','published_at':(now-timedelta(days=31)).isoformat()},
        {'title':'AI Evaluation Specialist','company':'Example Annual Lab','salary_period':'annual','salary_min':72000,'salary_max':90000},
        {'title':'Market Research Specialist','company':'Example Verify Studio','availability_verified':False,'checked_at':None},
    ]
    return [dict(base, **dict(c, source_id=str(i), source_url=f'https://example.org/jobs/{i}', application_url=f'https://example.org/jobs/{i}')) for i, c in enumerate(changes, 1)]

def live_fetch(args, now):
    if not args.accept_source_terms: raise ValueError('Read docs/sources.md and pass --accept-source-terms for personal/local use')
    parent = Path(args.output).parent
    parent.mkdir(parents=True, exist_ok=True)
    lock = parent / '.career-agent-fetch.lock'
    state = parent / '.career-agent-fetch-state.json'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.close(fd)
        history = load(state) if state.exists() else {}
        prior = history.get(args.source)
        if prior and now.timestamp() - prior < 6*3600: raise ValueError('Six-hour local cooldown is active for this source; do not bypass it')
        if Path(args.output).exists(): raise ValueError('Output directory already exists')
        # Save the attempt before contacting the source; failed attempts are not automatically retried.
        history[args.source] = now.timestamp()
        state.write_text(json.dumps(history), encoding='utf-8')
        return normalize(args.source, fetch(args.source), now)
    finally:
        lock.unlink(missing_ok=True)

def main(argv=None):
    parser = argparse.ArgumentParser(description='Local, explainable job screening. No applications are sent.')
    parser.add_argument('--version', action='version', version=__version__)
    sub = parser.add_subparsers(dest='command', required=True)
    demo = sub.add_parser('demo', help='Create a completely fictional offline report')
    demo.add_argument('--output', default='runs/demo')
    for name in ('screen', 'fetch'):
        cmd = sub.add_parser(name)
        cmd.add_argument('--profile', required=True)
        cmd.add_argument('--fx')
        cmd.add_argument('--output', required=True)
        if name == 'screen': cmd.add_argument('--input', required=True)
        else:
            cmd.add_argument('--source', choices=sorted(ENDPOINTS), required=True)
            cmd.add_argument('--accept-source-terms', action='store_true')
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc)
    try:
        profile = DEFAULT_PROFILE if args.command == 'demo' else validate_profile(load(args.profile))
        fx = None if args.command == 'demo' or not args.fx else load(args.fx)
        if fx is not None and (not isinstance(fx, dict) or not isinstance(fx.get('rates'), dict)):
            raise ValueError('FX must be an object with a rates object')
        rows = demo_rows(now) if args.command == 'demo' else load(args.input) if args.command == 'screen' else live_fetch(args, now)
        result = write_run(rows, profile, fx, now, args.output, args.command == 'demo')
        print(json.dumps({'output': str(Path(args.output).resolve()), 'counts': result['counts'], 'demo': result['demo']}))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f'Career Agent: {exc}\n')
