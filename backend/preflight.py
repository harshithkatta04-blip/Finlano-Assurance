"""Configuration readiness checks only. No network requests and no secret output."""
import argparse,os,sys
from urllib.parse import urlsplit
from . import config as cfg
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--remote',action='store_true')
    args=parser.parse_args()
    issues=[]
    if len(cfg.SECRET)<32:issues.append('Generate a signing secret with backend.bootstrap.')
    if not cfg.SYNTHETIC:issues.append('This release does not support customer data.')
    if not cfg.SOURCE.is_file():issues.append('Synthetic source snapshot is missing.')
    if cfg.MODE not in ('disabled','private','cloud','hybrid'):issues.append('Unknown LLM mode.')
    if cfg.MODE in ('cloud','hybrid') and os.getenv('EXTERNAL_LLM_ENABLED','false').lower()=='true':
        if not os.getenv('CLOUD_LLM_KEY') or not os.getenv('CLOUD_LLM_MODEL'):issues.append('Cloud key or model missing.')
        if urlsplit(os.getenv('CLOUD_LLM_URL','https://generativelanguage.googleapis.com/v1beta/openai')).scheme!='https':issues.append('Cloud URL must use HTTPS.')
    if cfg.MODE=='cloud' and os.getenv('EXTERNAL_LLM_ENABLED','false').lower()!='true':issues.append('Cloud inference explicitly disabled.')
    if cfg.MODE in ('private','hybrid'):
        if not os.getenv('PRIVATE_LLM_MODEL'):issues.append('Set an approved private model name.')
        if urlsplit(os.getenv('PRIVATE_LLM_URL','http://127.0.0.1:11434/v1')).scheme not in ('http','https'):issues.append('Private model URL invalid.')
    if args.remote:
        if not cfg.SECURE_COOKIE:issues.append('Remote TLS endpoint requires SECURE_COOKIE=true.')
        if not cfg.DATABASE_URL:issues.append('Remote evaluation requires a managed persistent PostgreSQL database.')
        if os.getenv('DEMO_PASSWORD'):issues.append('Remove shared DEMO_PASSWORD; provision unique reviewer accounts.')
    for issue in issues:print('BLOCKER:',issue)
    if issues:return 1
    print('Configuration checks passed. This is not a security, live-model, infrastructure or production certification.')
    return 0
if __name__=='__main__':sys.exit(main())
