/** Evidence-grounded follow-ups. No new audit, model call, or client-supplied facts. */
type Intent={kind:'intro'|'summary'|'explain'|'next';reference?:string};
type Finding={id:string;record_id:string;title:string;severity:string;kind:string;reason:string;policy?:{doc_id:string;content:string}|null;[key:string]:unknown};
type Report={findings:Finding[];stats:{checks:number;violations:number;control:string}[];total:number;policy_count:number;observation_count:number;as_of?:string};
export type InvestigationContext={query:string;report:Report;selectedId?:string};
type Answer={heading:string;paragraphs:string[];finding?:Finding};
export function followUpIntent(query:string):Intent|null{
 const q=query.trim().toLowerCase().replace(/[.!?]+$/,'').replace(/\s+/g,' ');
 if(/^(hi|hello|hey|who are you|what can you do|help|how can you help|how can you help me)$/.test(q))return {kind:'intro'};
 if(/^(?:(?:give|show|provide)(?: me)? (?:a |the )?)?(?:summary|summari[sz]e)(?: (?:of )?(?:(?:this|the|my|last|previous|current) )?(?:(?:last|previous|current) )?(?:audit|investigation|finding|findings|result|results|report))?$/.test(q)||/^summari[sz]e (?:it|this|the results)$/.test(q))return {kind:'summary'};
 if(/^(what should i do(?: next)?|what (?:is|are) (?:the )?next (?:step|steps)|what next|next steps?|recommend (?:next steps|actions)|how to proceed)$/.test(q))return {kind:'next'};
 const match=q.match(/^(?:explain|describe)(?: the| this| that)? (?:finding|record)\s+([a-z0-9_-]{2,40})$/)||q.match(/^(?:explain|describe)\s+([a-z]{1,8}-\d{2,}|[a-f0-9]{16})$/);
 if(match)return {kind:'explain',reference:match[1]};
 if(/^(?:explain|describe)(?: me)? (?:this|that|the|last) (?:finding|issue|observation)$/.test(q)||/^explain (?:this|it)$/.test(q))return {kind:'explain'};
 return null;
}
export function contextualAnswer(intent:Intent,ctx:InvestigationContext|null):Answer{
 if(intent.kind==='intro')return {heading:'Your assurance assistant',paragraphs:['I’m Finlano’s Audit Copilot. I can investigate supported controls, retrieve available policy clauses, and explain evidence-backed results.','Select a control or ask an audit question. After investigating, ask for a summary, explain a specific record, or ask what to do next. I cannot authorize audits, approve findings, or change source records.']};
 if(!ctx)return {heading:'Start with an investigation',paragraphs:['You do not have an audit result in this conversation yet. Run a supported control first; then I can answer using its actual results.']};
 const r=ctx.report,source='Based on the investigation: “'+ctx.query+'”.'+(r.as_of?' Source snapshot: '+r.as_of+'.':'');
 if(intent.kind==='summary'){
   const checks=r.stats.reduce((n,s)=>n+s.checks,0);
   const severity=Object.entries(r.findings.reduce<Record<string,number>>((counts,f)=>{counts[f.severity]=(counts[f.severity]||0)+1;return counts},{})).map(([s,n])=>n+' '+s).join(', ');
   return {heading:'Investigation summary',paragraphs:[source,r.stats.length+' control test(s) performed '+checks.toLocaleString()+' checks. '+r.total+' issue(s) detected: '+r.policy_count+' policy-backed candidate(s) and '+r.observation_count+' observation(s).',severity?'Detected issue severity: '+severity+'.':'No issues were detected in these selected checks. This is not a conclusion about controls outside the investigation.','A policy-backed candidate is not a formally released finding. Independent review and the authorized engagement workflow are required.']};
 }
 if(intent.kind==='explain'){
   const matches=intent.reference?r.findings.filter(f=>f.record_id.toLowerCase()===intent.reference||f.id.toLowerCase()===intent.reference):ctx.selectedId?r.findings.filter(f=>f.id===ctx.selectedId):r.findings.length===1?r.findings:[];
   if(matches.length!==1)return {heading:'Choose the finding to explain',paragraphs:[source,intent.reference?(matches.length>1?'More than one finding matches that record. Open the specific evidence row, then ask “Explain this finding”.':'That reference was not found in the current investigation.'):'Select an evidence row, or enter “Explain” followed by its record ID. Example: '+(r.findings[0]?'Explain '+r.findings[0].record_id:'run a control that returns findings')+'.']};
   const f=matches[0];return {heading:'Finding explanation',paragraphs:[source,'Record '+f.record_id+' · '+f.title+' · '+f.severity+' severity.',f.reason,f.policy?'The evidence has a matching applicable policy ('+f.policy.doc_id+'). It is a candidate pending authorized review.':'The source check detected an issue, but no matching active policy authorizes a formal finding. Treat it as an observation and verify the applicable policy.'],finding:f};
 }
 const guidance:string[]=[source,r.total?'Inspect the supporting evidence for the '+r.total+' detected issue(s).':'No issues were detected in these checks. Document the tested scope and limitations; do not infer unrelated controls are effective.'];
 if(r.policy_count)guidance.push('For the '+r.policy_count+' policy-backed candidate(s), validate the evidence and applicable policy. If formal testing is needed, use an authorized engagement and submit the consolidated report for independent lead review.');
 if(r.observation_count)guidance.push('Investigate the '+r.observation_count+' observation(s); confirm policy applicability or obtain additional evidence before classifying them as formal violations.');
 guidance.push('The CAE authorizes scope and report release. Business remediation and independent verification happen only through the authorized workflow. This advice does not create tickets or change the source records.');
 return {heading:'Recommended next steps',paragraphs:guidance};
}
