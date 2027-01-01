const test=require('node:test'),assert=require('node:assert/strict');
const {filterJobs,safeUrl,csvCell,exportCsv}=require('../src/career_agent/static/app.js');
const jobs=[{title:'AI Research',company:'Example Lab',description:'Evaluate models',source:'demo',source_url:'https://example.org/jobs/1',decision:{status:'review',tracks:['applied_ai'],freshness_band:'priority',reasons:[{message:'Unknown salary'}]}},{title:'Market Research',company:'Example Studio',description:'Research markets',decision:{status:'excluded',tracks:['market_intelligence'],freshness_band:'recent',reasons:[]}}];
const state={track:'all',status:'all',freshness:'all',search:''};
test('track and status filters combine',()=>{assert.equal(filterJobs(jobs,{...state,track:'applied_ai',status:'review'}).length,1);assert.equal(filterJobs(jobs,{...state,track:'applied_ai',status:'excluded'}).length,0)});
test('text search covers descriptions and employers',()=>{assert.equal(filterJobs(jobs,{...state,search:'MODELS'}).length,1);assert.equal(filterJobs(jobs,{...state,search:'Studio'}).length,1)});
test('freshness maximum includes priority',()=>{assert.equal(filterJobs(jobs,{...state,freshness:'recent'}).length,2);assert.equal(filterJobs(jobs,{...state,freshness:'priority'}).length,1)});
test('unsafe links and credentials cannot be clicked',()=>{for(const v of ['javascript:alert(1)','data:text/html,x','file:///x','https://user:pass@example.org/'])assert.equal(safeUrl(v),'')});
test('CSV escapes formulas, quotes and line breaks',()=>{assert.equal(csvCell('  =1+1'),'"\'  =1+1"');assert.equal(csvCell('a"b'),'"a""b"');assert.ok(exportCsv([jobs[0]]).includes('Unknown salary'))});
