import os
import sys
import tempfile
from pathlib import Path

# main.py and database.py read these when imported
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
