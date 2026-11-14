import os
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
os.environ['DATABASE_PATH'] = str(TESTS / 'test.sqlite3')
sys.path.insert(0,str(TESTS.parent))
