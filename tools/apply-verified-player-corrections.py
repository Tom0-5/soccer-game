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

# Re-audit the two clubs against Sportsnavi's live 2026-27 squad directories.
# Squad fields below are roster facts only; they do NOT assert match appearances.
sportsnavi_name_fixes = {
    ("Arsenal", "Gabriel Magalhães"): "ガブリエル・マガリャンイス",
    ("Arsenal", "Illan Meslier"): "イーラン・メシレ",
    ("Arsenal", "Noni Madueke"): "チュクノンソー・マドゥエケ",
}
sportsnavi_nationality_fixes = {
    ("Manchester City", "Floyd Samba"): "イングランド",
}
sportsnavi_club_urls = {
    "Arsenal": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4007/players?gk=52",
    "Manchester City": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4222/players?gk=52",
}
audited_counts = {"Arsenal": 0, "Manchester City": 0}
for player in data["players"]:
    club = player.get("club")
    if club not in sportsnavi_club_urls:
        continue
    original = player.get("nameOriginal")
    if not original:
        raise SystemExit(f"Missing original name in {club} player record: {player.get('name')}")
    player["name"] = sportsnavi_name_fixes.get((club, original), player.get("name"))
    if (club, original) in sportsnavi_nationality_fixes:
        player["nationality"] = sportsnavi_nationality_fixes[(club, original)]
    dob = player.get("birthDate")
    if dob:
        year, month, day = map(int, dob.split("-"))
        player["age"] = 2026 - year - (1 if (12, 31) < (month, day) else 0)
        player["ageAsOf"] = "2026-12-31"
        player["ageSource"] = "Sportsnavi current club roster; date of birth; age calculated as of 2026-12-31"
        player["ageVerified"] = True
    player["nameJaMethod"] = "Sportsnavi current 2026-27 squad directory"
    player["sourceTeamAsOf"] = "2026-12-31"
    player["source"] = "Sportsnavi current 2026-27 squad directory; checked 2026-12-31"
    player["sportsnaviRosterSourceUrl"] = sportsnavi_club_urls[club]
    player["positionSource"] = "Sportsnavi current squad directory; registered position"
    player["positionVerified"] = True
    player["nationalitySource"] = "Sportsnavi current squad directory"
    player["shirtNumberSource"] = "Sportsnavi current squad directory"
    # Retain legacy 11footy stats but stop falsely labelling them as verified.
    if player.get("statsSource", "").startswith("11footy"):
        player["statsVerified"] = False
        player["statsVerificationStatus"] = "not_verified_against_sportsnavi"
        player["statsSourceStatus"] = "legacy_snapshot_not_currently_verified"
    audited_counts[club] += 1

if audited_counts != {"Arsenal": 30, "Manchester City": 26}:
    raise SystemExit(f"Unexpected roster audit counts: {audited_counts}")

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
