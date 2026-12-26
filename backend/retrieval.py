"""Local metadata-filtered lexical retrieval. No outbound embeddings."""
import re, math
from collections import Counter
from .controls import active_policies
def terms(s):return [x for x in re.findall(r'[a-z0-9]+',s.lower()) if len(x)>1]
def search_policies(query,limit=5):
    documents=list(active_policies().values());q=set(terms(query));matches=[];seen=set()
    if not q:return []
    # Duplicate synthetic clauses have identical rule wording. Return distinct rules.
    parsed=[(p,Counter(terms(p['content']+' '+p['title']+' '+p['domain']))) for p in documents]
    freq={t:sum(t in c for _,c in parsed) for t in q}
    for p,c in parsed:
        score=sum((1+math.log(c[t]))*math.log(1+(len(parsed)+1)/(freq[t]+1)) for t in q if c[t])
        if score>0:matches.append((score,p))
    hits=[]
    for score,p in sorted(matches,key=lambda x:(-x[0],x[1]['doc_id'])):
        rule=p['content'].split(': ',1)[-1]
        if rule in seen:continue
        seen.add(rule);hits.append(p)
        if len(hits)>=limit:break
    return hits
