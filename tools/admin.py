"""Support administrator tool (not part of the customer app).
  python tools/admin.py list
  python tools/admin.py INK-2026-0001 --date "23 December 2026" --time "10:30 AM" --note "Optional"
"""
import argparse, sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src import escalation

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
p.add_argument("ticket")
for name in ("--note", "--date", "--time"):
    p.add_argument(name, default="")
a = p.parse_args()
if a.ticket == "list":
    for t in escalation.load():
        print(t["id"], "|", t["title"])
else:
    try:
        escalation.set_callback(a.ticket, a.date, a.time, a.note)
        print("Updated.")
    except ValueError as error:
        sys.exit(str(error))
