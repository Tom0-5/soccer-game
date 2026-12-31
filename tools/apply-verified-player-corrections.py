# Trigger verified correction workflow\n#!/usr/bin/env python3
import json, re
from pathlib import Path

path = Path("index.html")
html = path.read_text(encoding="utf-8")
marker = "const EMBEDDED_MARKET_DATA = "
start = html.index(marker) + len(marker)
depth = 0
in_string = False
escaped = False
end = None
for i in range(start, len(html)):
    ch = html[i]
    if in_string:
        if escaped: escaped = False
        elif ch == "\\": escaped = True
        elif ch == '"': in_string = False
    else:
        if ch == '"': in_string = True
        elif ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
if end is None:
    raise SystemExit("Could not locate embedded market JSON")

data = json.loads(html[start:end])
matches = [p for p in data["players"] if p.get("playerId") == "6730" or p.get("nameOriginal") == "Bruno Fernandes"]
if len(matches) != 1:
    raise SystemExit(f"Expected exactly one Bruno Fernandes record, found {len(matches)}")
p = matches[0]
p.update({
    "name": "ブルーノ・フェルナンデス",
    "age": 32,
    "shirtNumber": "8",
    "nationality": "ポルトガル",
    "nameJaMethod": "Sportsnavi official roster",
    "birthDate": "1994-09-08",
    "ageAsOf": "2026-12-31",
    "ageSource": "Sportsnavi: https://soccer.yahoo.co.jp/ws/category/eng/teams/4080/players/4898",
    "ageVerified": True,
    "positionRegistrationStatus": "registered-category-fallback",
    "positionSource": "Sportsnavi Manchester United roster: MF; https://soccer.yahoo.co.jp/ws/category/eng/teams/4080/directory",
    "positionVerified": True,
    "sourceTeamAsOf": "2026-12-31",
    "source": "Sportsnavi Manchester United roster/profile; verified 2026-12-31"
})
html = html[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + html[end:]

css_anchor = "  th.market-sortable { cursor: pointer; user-select: none; white-space: nowrap; }"
css = "  .market-player-name { min-width: 190px; white-space: normal; word-break: keep-all; overflow-wrap: break-word; }\\n  .market-player-name strong { display: block; line-height: 1.45; }\\n"
if ".market-player-name {" not in html:
    if css_anchor not in html: raise SystemExit("Market CSS anchor missing")
    html = html.replace(css_anchor, css + css_anchor, 1)

cell = '<td><strong>${m.name}</strong><div class="muted" style="font-size:11px;">${m.nameOriginal ? m.nameOriginal : ""}</div></td>'
replacement = '<td class="market-player-name"><strong>${m.name}</strong><div class="muted" style="font-size:11px;">${m.nameOriginal ? m.nameOriginal : ""}</div></td>'
if cell in html:
    html = html.replace(cell, replacement, 1)
elif replacement not in html:
    raise SystemExit("Market player name cell not found")

# Normalize the CSS newlines if an earlier run inserted literal backslash-n text.
html = html.replace(
    'overflow-wrap: break-word; }\\\\n  .market-player-name strong { display: block; line-height: 1.45; }\\\\n  th.market-sortable',
    'overflow-wrap: break-word; }\\n  .market-player-name strong { display: block; line-height: 1.45; }\\n  th.market-sortable'
)

path.write_text(html, encoding="utf-8")
print("Corrected Bruno Fernandes: age=32, DOB=1994-09-08, nationality=Portugal, shirt=8, position=MF.")
print("Added market player-name layout rule.")
print(f"Player records: {len(data['players'])}")
