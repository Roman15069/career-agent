'use strict';
const TRACKS = {applied_ai:'Applied AI Research', b2b_lead:'B2B Lead Research', automation:'AI Workflow / Automation', market_intelligence:'Market & Competitive Intelligence'};
const STATUS = {qualified:'Meets recorded rules',review:'Needs clarification',excluded:'Excluded'};
function filterJobs(jobs, state) {
  const query = (state.search || '').trim().toLowerCase();
  return jobs.filter(j => (state.track === 'all' || j.decision.tracks.includes(state.track)) &&
    (state.status === 'all' || j.decision.status === state.status) &&
    (state.freshness === 'all' || (state.freshness === 'recent' ? ['priority','recent'].includes(j.decision.freshness_band) : j.decision.freshness_band === state.freshness)) &&
    (!query || [j.title,j.company,j.description].join(' ').toLowerCase().includes(query)));
}
function safeUrl(value) {
  try {const url = new URL(value); return ['https:','http:'].includes(url.protocol) && !url.username && !url.password ? url.href : '';} catch {return '';}
}
function csvCell(value) {
  let text = String(value ?? '');
  if (/^\s*[=+@-]/.test(text) || /^[\t\r\n]/.test(text)) text = "'" + text;
  return '"' + text.replace(/"/g,'""') + '"';
}
function exportCsv(jobs) {
  return '\ufeff' + [['Title','Company','Status','Tracks','Salary','Currency','Tax basis','Source','Listing URL','Reasons'], ...jobs.map(j => [j.title,j.company,STATUS[j.decision.status],j.decision.tracks.join('; '),j.decision.monthly_base,j.decision.currency,j.decision.tax_basis,j.source,safeUrl(j.source_url),j.decision.reasons.map(r=>r.message).join('; ')])].map(row=>row.map(csvCell).join(',')).join('\r\n');
}
if (typeof module !== 'undefined') module.exports = {filterJobs, safeUrl, csvCell, exportCsv};
if (typeof document !== 'undefined') {
  const report = JSON.parse(document.getElementById('report-data').textContent);
  const state = {search:'',track:'all',status:'all',freshness:'all'};
  const $ = id => document.getElementById(id);
  const el = (tag, text, cls) => {const n=document.createElement(tag); if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
  $('demo-banner').hidden = !report.demo;
  $('count-all').textContent=report.jobs.length;
  for (const k of ['qualified','review','excluded']) $('count-'+k).textContent=report.counts[k];
  const p=report.profile;
  for(const text of [p.country+' · remote',p.minimum_monthly.toLocaleString('en-US')+' '+p.currency+' / month · '+p.tax_basis,'Priority: '+p.priority_days+' days','Max age: '+p.max_days+' days']) $('profile').append(el('span',text));
  $('generated').textContent=(report.demo?'Fictional demo generated ':'Report generated ')+new Date(report.generated_at).toLocaleString('en-GB',{timeZone:'UTC'})+' UTC';
  for (const [key,label] of [['all','All research tracks'],...Object.entries(TRACKS)]) {
    const button=el('button',label);button.type='button';button.dataset.track=key;button.setAttribute('aria-pressed',String(key==='all'));
    button.addEventListener('click',()=>{state.track=key;for(const b of $('tracks').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b===button));draw();});$('tracks').append(button);
  }
  function card(job) {
    const d=job.decision, node=el('article',undefined,'job');
    const top=el('div',undefined,'job-top'), identity=el('div');
    identity.append(el('div',job.company || 'Employer not stated','company'),el('h3',job.title));
    const meta=el('div',undefined,'job-meta');
    meta.append(el('span',d.monthly_base===null?'Salary requires clarification':d.monthly_base.toLocaleString('en-US')+' '+d.currency+' / month · '+d.tax_basis,'salary'));
    meta.append(el('span',job.remote===true?'Remote':job.remote===false?'On-site / hybrid':'Remote unconfirmed'));
    meta.append(el('span',d.source_date_age_days===null?'Date unknown':Math.max(0,Math.floor(d.source_date_age_days))+' days old'));
    identity.append(meta);top.append(identity,el('span',STATUS[d.status],'badge '+d.status));node.append(top);
    const bottom=el('div',undefined,'job-bottom'), tags=el('div');
    for(const t of d.tracks)tags.append(el('span',TRACKS[t] || t,'track-tag'));
    if(!d.tracks.length)tags.append(el('span','Outside supported tracks','track-tag'));
    bottom.append(tags);
    const url=safeUrl(job.source_url);
    if(url){const a=el('a',(report.demo?'Fictional example':job.source)+' ↗');a.href=url;a.target='_blank';a.rel='noopener noreferrer';bottom.append(a);}
    node.append(bottom);
    const details=el('details'), summary=el('summary',d.reasons.length ? 'Why this decision · '+d.reasons.length+' checks need attention' : 'Why this decision · recorded checks passed');details.append(summary);
    const ul=el('ul');
    if(!d.reasons.length)ul.append(el('li',report.demo?'Fictional evidence satisfies this test profile. This is not a real job.':'Recorded fields satisfy the configured rules. Confirm employer facts and eligibility before acting.'));
    for(const r of d.reasons){const li=el('li',r.message);li.append(el('span',r.code,'reason-code'));if(r.evidence)li.append(el('span',typeof r.evidence==='string'?r.evidence:JSON.stringify(r.evidence),'evidence'));ul.append(li);}
    details.append(ul,el('p',job.description || 'No complete description supplied.','description'));
    details.append(el('p','Availability evidence: '+(job.availability_method || 'not specified')+'. Candidate experience and legal work eligibility are not assessed.','muted'));
    node.append(details);return node;
  }
  function draw(){const rows=filterJobs(report.jobs,state);$('visible-count').textContent=rows.length;$('results').replaceChildren(...rows.map(card));$('empty').hidden=rows.length!==0;}
  for(const id of ['search','status','freshness']) $(id).addEventListener(id==='search'?'input':'change',()=>{state[id]=$(id).value;draw();});
  $('reset').addEventListener('click',()=>{Object.assign(state,{search:'',track:'all',status:'all',freshness:'all'});$('search').value='';$('status').value='all';$('freshness').value='all';for(const b of $('tracks').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.track==='all'));draw();});
  $('export').addEventListener('click',()=>{const url=URL.createObjectURL(new Blob([exportCsv(filterJobs(report.jobs,state))],{type:'text/csv;charset=utf-8'}));const a=el('a');a.href=url;a.download=report.demo?'fictional-demo.csv':'career-agent-filtered.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  draw();
}
