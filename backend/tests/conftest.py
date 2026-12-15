import os
import sys
from pathlib import Path

# Ensure backend package is importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use an isolated test database before importing app settings
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_unilab_access.db")
os.environ.setdefault("APP_ENV", "test")
