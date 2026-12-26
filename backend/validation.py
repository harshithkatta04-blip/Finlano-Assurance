"""Conservative human-text checks; plausibility is not proof or semantic verification."""
import re, unicodedata
from pydantic import field_validator
from typing import Annotated
from pydantic import AfterValidator

def meaningful(value: str, minimum=2) -> str:
    value=unicodedata.normalize('NFKC',value).strip()
    if any(unicodedata.category(c) in ('Cc','Cf') and c not in '\n\t' for c in value):
        raise ValueError('Remove hidden or unsupported control characters.')
    words=re.findall(r"[^\W\d_]+",value,flags=re.UNICODE)
    def useful(w):
        w=w.lower()
        if len(w)<2 or len(set(w))<2 or re.search(r'(.)\1{3,}',w):return False
        if w.isascii() and (len(w)>3 and not re.search(r'[aeiouy]',w)):return False
        if re.fullmatch(r'(?:asdf|qwer|zxcv|test|dummy|blah|foo|bar|lorem|ipsum|abc|xyz)+',w):return False
        return True
    valid={w.lower() for w in words if useful(w)}
    if len(valid)<minimum or len(valid)<len(set(w.lower() for w in words if len(w)>1))*0.55:
        raise ValueError('Enter a meaningful explanation with specific, distinct words; placeholders and keyboard noise are not accepted.')
    return value

ShortText=Annotated[str,AfterValidator(lambda v:meaningful(v,2))]
def audit_text(v):
    v=meaningful(v,3)
    if not re.search(r'\b(?:audit\w*|review\w*|scope|risk\w*|control\w*|evidence|polic\w*|approv\w*|authoriz\w*|report\w*|compliance|exception\w*|remediat\w*|correct\w*|validat\w*|verif\w*|independent|witness\w*|budget|resource\w*|effort|workload|findings?|business|allocation|issue\w*|vendor\w*|access|test\w*|cancel\w*|rework|capacity|return\w*|document\w*|timing|baseline)\b',v,re.I):
        raise ValueError('Describe an audit-related reason, evidence, control, finding or resource decision.')
    return v
DecisionText=Annotated[str,AfterValidator(audit_text)]
