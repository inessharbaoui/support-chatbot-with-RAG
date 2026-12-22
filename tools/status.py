"""Demo only: python tools/status.py INK-2026-0001 review|waiting|resolved ["note"]"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src import escalation
escalation.set_status(*sys.argv[1:4])
print("Updated.")
