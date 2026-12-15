"""Turn the graduates workbook (Stage10_Master + Career_History) into data/graduates.json.

    python tools/import_graduates.py path/to/La_Masia_Graduates.xlsx

Copies the workbook's values as they are; a cell that is empty stays out of the record. Needs openpyxl."""
import json
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
career = {}
for pid, _, club, country, start, end, kind in wb["Career_History"].iter_rows(min_row=2, values_only=True):
    if pid:
        career.setdefault(pid, []).append({k: v for k, v in (("club", club), ("country", country), ("from", start), ("to", end),
                                                             ("loan", kind == "Loan")) if v not in (None, "", False)})
rows = []
head = [c.value for c in wb["Stage10_Master"][1]]
for r in wb["Stage10_Master"].iter_rows(min_row=2, values_only=True):
    x = dict(zip(head, r))
    if not x["Player_ID"]:
        continue
    yes = lambda v: v == "כן"
    rec = {"id": x["Player_ID"], "name_he": x["Full_Name_Hebrew"], "name_lat": x["Full_Name_Original"], "born": x["Date_of_Birth"],
           "pos": x["Primary_Position"], "pos2": x["Secondary_Positions"], "club_he": x["Current_Club_Hebrew"], "club": x["Current_Club_Original"],
           "country": x["Club_Country"], "league": x["Current_League"], "tier": x["League_Tier"],
           "masia_from": x["La_Masia_Join_Year"], "masia_to": x["La_Masia_End_Year"], "left_barca": x["Barcelona_Departure_Year"],
           "loan": yes(x["Is_On_Loan"]), "parent": x["Parent_Club"], "free": yes(x["Is_Free_Agent"]),
           "verified": x["Verification_Status"] == "מאומת", "career": career.get(x["Player_ID"], [])}
    rows.append({k: v for k, v in rec.items() if v not in (None, "", "ללא") or k in ("loan", "free", "verified")})
pending = [dict(zip(("id", "name", "field", "note"), r)) for r in wb["Pending_Verification"].iter_rows(min_row=2, values_only=True) if r[0]]
out = {"_about": "La Masia graduates playing outside Barcelona's first team, from the page admin's workbook (" + Path(sys.argv[1]).name + "). "
       "Imported as given by tools/import_graduates.py; 'pending' lists the fields the workbook itself marks as still open.",
       "as_of": "2026-12-15", "graduates": rows, "pending": pending}
(ROOT / "data/graduates.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(rows), "graduates,", sum(len(x["career"]) for x in rows), "career steps,", len(pending), "pending")
