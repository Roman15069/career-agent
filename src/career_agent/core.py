"""Deterministic vacancy screening. No LLM, outbound messages or personal credentials."""
from __future__ import annotations

import copy
import hashlib
import html
import json
import math
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

UTC = timezone.utc
TRACK_LABELS = {
    'applied_ai':'Applied AI Research Specialist',
    'b2b_lead':'B2B Lead Research Specialist',
    'automation':'AI Workflow / Automation Specialist',
    'market_intelligence':'Market & Competitive Intelligence Specialist',
}

class _Text(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self, data): self.parts.append(data)

def plain(value):
    parser=_Text()
    try: parser.feed(str(value or '')); parser.close(); return re.sub(r'\s+',' ',html.unescape(' '.join(parser.parts))).strip()
    except Exception: return str(value or '')[:100000]

def dt(value):
    try:
        if isinstance(value,(int,float)): return datetime.fromtimestamp(value,UTC)
        if not value:return None
        parsed=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
    except (ValueError,TypeError,OverflowError,OSError):return None

def number(value):
    try:
        if value is None or isinstance(value,bool):return None
        n=float(value)
        return n if math.isfinite(n) and n>=0 else None
    except (ValueError,TypeError):return None

def canonical_url(value):
    try:
        u=urlsplit(str(value or ''))
        if u.scheme not in ('http','https') or not u.netloc or u.username is not None or u.password is not None:return ''
        query=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ('ref','source','referrer','fbclid','gclid')]
        return urlunsplit((u.scheme.lower(),u.netloc.lower(),u.path.rstrip('/') or '/',urlencode(sorted(query)),''))
    except ValueError:return ''

def strong_url(value):
    normalized=canonical_url(value)
    if not normalized:return ''
    u=urlsplit(normalized)
    if u.path.lower() in ('/','/jobs','/careers','/career','/apply','/vacancies') and not u.query:return ''
    return normalized

def detect_tax(text):
    low=text.lower()
    net=bool(re.search(r'на руки|после (?:вычета )?налог|net (?:monthly )?(?:salary|pay|compensation)|(?:salary|pay).{0,25}after tax',low))
    gross=bool(re.search(r'до вычета налог|\bgross\b|before tax',low))
    return 'net' if net and not gross else 'gross' if gross and not net else 'unknown'

def tracks_for(job):
    title=plain(job.get('title')).lower();text=(title+' '+plain(job.get('description'))).lower();found=[]
    ai=r'\bai\b|\bllm\b|genai|artificial intelligence|искусственн.{0,10}интеллект|\bии\b'
    research=r'research|evalua|исслед|оценк|rlhf|trainer'
    if re.search(ai,title) and re.search(research,title):found.append('applied_ai')
    if re.search(r'lead generation|лидогенерац|prospect research|b2b.{0,25}research|sales research|account research|исслед.{0,25}лид|поиск.{0,20}(?:клиент|лид)',title) or (re.search('lead research',title) and re.search('b2b|prospect|sales|лид|клиент',text)):found.append('b2b_lead')
    if re.search(r'workflow|no[- ]code|n8n|автоматизац',title) or (re.search('automation',title) and re.search('business process|workflow|no[- ]code|zapier|make.com|n8n|бизнес',text)):found.append('automation')
    if re.search(r'market(?:ing)? research|competitive intelligence|market intelligence|конкурентн.{0,15}(?:развед|аналит|исслед)|исследова.{0,20}рынк|исследовател.{0,20}рынк|рыночн.{0,10}аналит',title):found.append('market_intelligence')
    if re.search(r'market analyst|strategic insights',title) and re.search(r'market|рынк',text):found.append('market_intelligence')
    if re.search(r'\b(?:evaluate|review|assess|critique|rate)\b.{0,22}(?:ai.generated|ai responses|ai conversations|ai systems|model outputs)|\b(?:train|improve)\b.{0,25}(?:next.generation ai|ai models)|\b(?:label|classify|annotate)\b.{0,40}model outputs|ai (?:conversation |safety )?evaluation|ai.generated.{0,45}(?:review|evaluat|feedback)|(?:benchmark suites|evaluation frameworks).{0,150}(?:ai|model)',text):found.append('applied_ai')
    if re.search(r'\b(?:evaluate|review|assess)\b.{0,22}ai.narrated|ai.narrated.{0,100}\b(?:assess|evaluate)\b',text):found.append('applied_ai')
    if re.search(r'leads? generation',title):found.append('b2b_lead')
    if re.search(r'\b(?:design|build|implement|own)\b.{0,55}(?:workflow automation|cross.system workflows|business workflows)',text) and re.search(r'\bn8n\b|zapier|workato|make\.com|native apis|no[- ]code',text) and not re.search(r'customer service|customer support|customer success|brand manager|marketing intern',title):found.append('automation')
    return sorted(set(found))

def _nonnegated_match(pattern,text):
    for match in re.finditer(pattern,text,re.I):
        prefix=text[max(0,match.start()-55):match.start()]
        if re.search(r'(?:\bno\b|\bnot\b|\bwithout\b|без|не требуется|не нужно|не предполагает|не прид[её]тся)[^.!?;]{0,45}$',prefix,re.I):continue
        return text[max(0,match.start()-35):min(len(text),match.end()+50)]
    return None

def aliases_for(job):
    result=set()
    if job.get('source') and job.get('source_id') not in (None, ''):
        result.add('id:'+str(job['source'])+':'+str(job['source_id']))
    for field in ('source_url','original_url','application_url'):
        u=strong_url(job.get(field))
        if u:result.add('url:'+u)
    return result

def deduplicate(jobs):
    groups=[]
    for candidate in jobs:
        keys=aliases_for(candidate)
        if not keys: raise ValueError('Each job needs a source identity or direct HTTP(S) URL')
        matches=[g for g in groups if keys & g['keys']]
        merged={'keys':set(keys),'rows':[candidate]}
        for g in matches:merged['keys'].update(g['keys']);merged['rows'].extend(g['rows']);groups.remove(g)
        groups.append(merged)
    result=[]
    for g in groups:
        rows=g['rows'];base=copy.deepcopy(max(rows,key=lambda j:(bool(j.get('description_complete')),len(j.get('description','')),bool(j.get('availability_verified')))))
        origins={}
        for row in rows:
            origin={k:row.get(k) for k in ('source','source_id','source_url','application_url','active','checked_at','availability_method')};origins[(origin['source'],origin['source_id'])]=origin
        base['origins']=list(origins.values());base['identity_aliases']=sorted(g['keys']);base['found_via_tracks']=sorted({t for j in rows for t in j.get('found_via_tracks',[])})
        states={j.get('active') for j in rows if j.get('active') is not None}
        if states=={True,False}:base['source_status_conflict']=True;base['active']=None;base['availability_verified']=False
        base['job_key']=hashlib.sha256(min(g['keys']).encode()).hexdigest()[:24];result.append(base)
    title_groups={}
    for j in result:
        key=' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',j.get('company','')+' '+j.get('title','')).lower()));title_groups.setdefault(key,[]).append(j)
    for matches in title_groups.values():
        if len(matches)>1:
            for j in matches:j['possible_duplicate_keys']=[v['job_key'] for v in matches if v is not j]
    return result

class JobStore:
    def __init__(self,path):
        self.connection=sqlite3.connect(path)
        self.connection.executescript('CREATE TABLE IF NOT EXISTS jobs (job_key TEXT PRIMARY KEY,payload TEXT NOT NULL,first_seen TEXT NOT NULL,last_run TEXT NOT NULL); CREATE TABLE IF NOT EXISTS aliases (alias TEXT PRIMARY KEY,job_key TEXT NOT NULL);')
    def __enter__(self):return self
    def __exit__(self,*args):self.connection.close()
    def save(self,run_id,jobs):
        with self.connection:
            for job in jobs:
                aliases=job.get('identity_aliases') or sorted(aliases_for(job));existing=set()
                for alias in aliases:
                    r=self.connection.execute('SELECT job_key FROM aliases WHERE alias=?',(alias,)).fetchone()
                    if r:existing.add(r[0])
                key=min(existing) if existing else job.get('job_key') or hashlib.sha256(min(aliases).encode()).hexdigest()[:24]
                old_origins={}
                for prior_key in existing:
                    prior=self.connection.execute('SELECT payload FROM jobs WHERE job_key=?',(prior_key,)).fetchone()
                    if prior:
                        for origin in json.loads(prior[0]).get('origins',[]):old_origins[(origin.get('source'),origin.get('source_id'))]=origin
                for duplicate in existing-{key}:
                    self.connection.execute('UPDATE aliases SET job_key=? WHERE job_key=?',(key,duplicate));self.connection.execute('DELETE FROM jobs WHERE job_key=?',(duplicate,))
                payload=copy.deepcopy(job);payload['job_key']=key
                for origin in payload.get('origins',[]):old_origins[(origin.get('source'),origin.get('source_id'))]=origin
                if old_origins:payload['origins']=list(old_origins.values())
                self.connection.execute('INSERT INTO jobs VALUES(?,?,?,?) ON CONFLICT(job_key) DO UPDATE SET payload=excluded.payload,last_run=excluded.last_run',(key,json.dumps(payload,ensure_ascii=False),datetime.now(UTC).isoformat(),run_id))
                for alias in aliases:self.connection.execute('INSERT INTO aliases VALUES(?,?) ON CONFLICT(alias) DO UPDATE SET job_key=excluded.job_key',(alias,key))
    def count(self):return self.connection.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]
    def current(self,run_id):return [json.loads(v[0]) for v in self.connection.execute('SELECT payload FROM jobs WHERE last_run=?',(run_id,))]
