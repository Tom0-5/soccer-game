#!/usr/bin/env python3
"""Reconcile embedded game ages with 11footy global player IDs and birth dates."""
import csv, datetime as dt, json, re, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
ZIP = Path("players.csv.zip")
AS_OF = dt.date(2026, 12, 31)
LEAGUES = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}

html = INDEX.read_text(encoding="utf-8")
marker = "const EMBEDDED_MARKET_DATA = "
end_marker = ";let REAL_MARKET_POOL"
start = html.find(marker)
end = html.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate EMBEDDED_MARKET_DATA in index.html")
embedded = json.loads(html[start + len(marker):end])
game_players = embedded.get("players", embedded)
game_players = [p for p in game_players if p.get("league") in LEAGUES]

with zipfile.ZipFile(ZIP) as archive:
    candidates = [n for n in archive.namelist() if n.lower().endswith("players.csv")]
    if not candidates:
        raise SystemExit("players.csv not found in source ZIP")
    with archive.open(candidates[0]) as raw:
        rows = list(csv.DictReader((line.decode("utf-8-sig") for line in raw)))

source_by_id = {str(row.get("player_id", "")).strip(): row for row in rows if row.get("player_id")}
def age_on(birth):
    try:
        born = dt.date.fromisoformat(birth[:10])
    except (TypeError, ValueError):
        return None
    return AS_OF.year - born.year - ((AS_OF.month, AS_OF.day) < (born.month, born.day))

details = []
for p in game_players:
    pid = str(p.get("playerId", "")).strip()
    src = source_by_id.get(pid)
    birth = (src or {}).get("birth_date") or ""
    calc = age_on(birth)
    details.append({
        "playerId": pid, "name": p.get("nameOriginal") or p.get("name"),
        "club": p.get("club"), "league": p.get("league"),
        "embeddedAge": p.get("age"), "sourceBirthDate": birth or None,
        "calculatedAgeAsOf2026_12_31": calc,
        "ageDifference": (calc - int(p["age"])) if calc is not None and str(p.get("age", "")).isdigit() else None,
        "sourceMatch": bool(src),
    })

summary = {}
for league in sorted(LEAGUES):
    group = [x for x in details if x["league"] == league]
    matched = [x for x in group if x["sourceMatch"]]
    dated = [x for x in matched if x["calculatedAgeAsOf2026_12_31"] is not None]
    summary[league] = {
        "embeddedPlayers": len(group),
        "matchedByGlobalPlayerId": len(matched),
        "unmatchedIds": len(group) - len(matched),
        "matchedWithBirthDate": len(dated),
        "matchedWithoutBirthDate": len(matched) - len(dated),
        "embeddedAge24": sum(x["embeddedAge"] == 24 for x in group),
        "sourceCalculatedAge24": sum(x["calculatedAgeAsOf2026_12_31"] == 24 for x in dated),
        "ageMismatchCount": sum(x["ageDifference"] not in (None, 0) for x in dated),
        "age24ButSourceNot24": sum(x["embeddedAge"] == 24 and x["calculatedAgeAsOf2026_12_31"] not in (None, 24) for x in dated),
    }

report = {
    "source": "11footy players.csv.zip, release 11footy-2026-11-10",
    "sourceLicense": "CC BY-NC 4.0; attribution 11footy",
    "ageReferenceDate": AS_OF.isoformat(),
    "sourceRows": len(rows),
    "embeddedEuropeanPlayers": len(details),
    "summaryByLeague": summary,
    "details": details,
}
Path("age-reconciliation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
with Path("age-reconciliation.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(details[0].keys()))
    writer.writeheader()
    writer.writerows(details)
print(json.dumps({"sourceRows": len(rows), "embeddedPlayers": len(details), "summaryByLeague": summary}, ensure_ascii=False, indent=2))
