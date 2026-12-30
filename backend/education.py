"""Public educational topics are exact, separate intents, not internal audit plans."""
import os
import httpx
from . import config as cfg
from .agent import log_route

TOPICS={
 'mfa':('Multi-factor authentication','Multi-factor authentication requires more than one distinct factor to verify identity. For example, a password and a security key.'),
 'segregation of duties':('Segregation of duties','Segregation of duties separates incompatible responsibilities, such as creating and approving a transaction, to reduce errors and fraud.'),
 'soc 2':('SOC 2','SOC 2 is a framework for independent reporting on controls relevant to selected Trust Services Criteria. It is an attestation report, not a certification.'),
 'dpa':('Data processing agreement','A data processing agreement sets expectations and responsibilities when one organization processes personal data for another.'),
 'internal audit':('Internal audit','Internal audit provides independent, risk-based assurance and advice on governance, risk management and controls.')
}

def topic_for(query):
    normalized=' '.join(query.casefold().strip().rstrip('?').split())
    for k in TOPICS:
        if normalized in (f'what is {k}',f'explain {k}',f'define {k}'):
            return k
    return None

def answer(query,actor):
    topic=topic_for(query)
    if not topic:return None
    label,definition=TOPICS[topic]
    route='deterministic'; status='General educational explanation from the local reference library.'
    # Existing deploy opt-in is retained, but now controls only educational requests.
    if cfg.MODE in ('cloud','hybrid') and cfg.SYNTHETIC and os.getenv('EXTERNAL_LLM_ENABLED','false').lower()=='true' and (cfg.MODE=='cloud' or os.getenv('HYBRID_CLOUD_FOR_CATALOG','false').lower()=='true'):
        key=os.getenv('CLOUD_LLM_KEY',''); model=os.getenv('CLOUD_LLM_MODEL','')
        if key and model:
            try:
                with httpx.Client(timeout=15,follow_redirects=False,trust_env=False) as client:
                    r=client.post(os.getenv('CLOUD_LLM_URL','https://generativelanguage.googleapis.com/v1beta/openai').rstrip('/')+'/chat/completions',headers={'Authorization':'Bearer '+key},json={'model':model,'messages':[{'role':'system','content':'Give a brief general educational definition. No company-specific claims or advice. Use plain text.'},{'role':'user','content':'Explain the general public concept: '+label}],'temperature':0,'max_tokens':300})
                    r.raise_for_status()
                    value=r.json()['choices'][0]['message']['content']
                    if not isinstance(value,str) or not 10<=len(value)<=3000:raise ValueError('Invalid explanation')
                definition=value;route='cloud';status='External model answered a public educational topic; no company data or original prompt sent.'
                log_route(actor,'cloud','public-education',['topic'])
            except Exception:
                log_route(actor,'cloud','provider-failed',['topic']);status='External model unavailable; local reference shown.'
    return {'route':route,'status':status,'selected':[],'steps':['Public educational topic','No internal source access'],'answer':{'heading':label,'paragraphs':[definition,'General background only; verify applicable company policy before making audit decisions.']}}
