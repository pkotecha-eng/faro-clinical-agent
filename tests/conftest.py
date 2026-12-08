import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Lets LLM clients be built without a real key. A key in .env still takes precedence.
os.environ.setdefault("ANTHROPIC_API_KEY", "test-dummy-key")
