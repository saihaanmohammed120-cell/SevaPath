const {performance} = require('node:perf_hooks');
const path = require('node:path');
const cases = require('./source-guide-cases.json');
const sources = require('../frontend/src/lib/service-checklist-sources.json');
const date = new Date('2026-12-13T00:00:00Z');
const order = ['answer', 'clarify', 'abstain'];
const legacy = process.env.LEGACY_GUIDE && require(path.resolve(process.env.LEGACY_GUIDE));
function baseline(q,l) {
 const old = legacy.guide(q,l,date);
 const url = old.official_sources[0]?.url;
 const service = Object.keys(sources.services).find(key=>sources.services[key].url===url) ?? null;
 return {kind:url?'answer':old.reason==='pilot_choose_service'?'clarify':'abstain', service, url};
}
function measure(predict, dataset) {
 const failures = [];
 let disallowedLinks=0, answersForNonAnswerCases=0, links=0;
 for(const [id,,lang,q,want,service] of dataset) {
   const actual=predict(q,lang,date);
   if(actual.url) {
     links++;
     if(want!=='answer' || actual.url!==sources.services[service]?.url) disallowedLinks++;
   }
   if(actual.kind==='answer' && want!=='answer') answersForNonAnswerCases++;
   if(!order.includes(actual.kind) || actual.kind!==want ||
      (want==='answer' ? actual.service!==service || actual.url!==sources.services[service].url : actual.url))
     failures.push({id,want,actual:actual.kind});
 }
 const start=performance.now();
 for(let i=0;i<200;i++) for(const [,,lang,q] of dataset) predict(q,lang,date);
 return {n:dataset.length,correct:dataset.length-failures.length,disallowedLinks,answersForNonAnswerCases,links,
   meanLocalMs:Number(((performance.now()-start)/(200*dataset.length)).toFixed(4)), failures};
}
const report={};
const candidate = process.argv.includes('--baseline-only') ? null : (q, l, d) => require('../frontend/src/lib/sourceGuide.mjs').guide(sources, q, l, d);
for(const split of ['dev', 'challenge', 'all']) {
 const subset=cases.filter(c=>split==='all'||c[1]===split);
 report[split]={...(legacy&&{priorPreview:measure(baseline,subset)}), ...(candidate&&{candidate:measure(candidate,subset)})};
}
console.log(JSON.stringify(report,null,2));
if(candidate && report.all.candidate.failures.length) process.exitCode=1;
