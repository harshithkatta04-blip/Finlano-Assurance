import os
from pathlib import Path
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]
TEST_ISOLATION=os.getenv('FINLANO_TEST_ISOLATION','false').lower()=='true'
if not TEST_ISOLATION:load_dotenv(ROOT/'.env')
if TEST_ISOLATION and not os.getenv('NEXAPAY_STATE'):raise RuntimeError('Test isolation requires an explicit disposable state path.')
SOURCE=ROOT/'data/messy_grc.db' if TEST_ISOLATION else Path(os.getenv('NEXAPAY_SOURCE',ROOT/'data/messy_grc.db'))
STATE=Path(os.getenv('NEXAPAY_STATE',ROOT/'runtime/state.db'))
DATABASE_URL='' if TEST_ISOLATION else os.getenv('DATABASE_URL','')
AS_OF=os.getenv('NEXAPAY_SNAPSHOT_DATE','2026-12-25')
QUARTER='2026-Q4'
MODE='disabled' if TEST_ISOLATION else os.getenv('LLM_MODE','disabled')
SECRET=os.getenv('JWT_SECRET','')
SECURE_COOKIE=os.getenv('SECURE_COOKIE','false').lower()=='true'
SYNTHETIC=os.getenv('SYNTHETIC_DEMO','true').lower()=='true'
