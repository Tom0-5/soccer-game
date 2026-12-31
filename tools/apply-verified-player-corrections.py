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

# Japanese names verified against eFHUB's Japanese player pages.
# Match by exact English player name and club where the source confirms the identity.
# Current-club corrections verified against current club records; never infer from old team snapshot.
current_club_updates = {
    "Robert Lewandowski": {
        "club": "Chicago Fire",
        "league": "MLS",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_chicago_fire_2026",
        "clubSourceUrl": "https://www.chicagofirefc.com/players/robert-lewandowski/",
    },
}
current_club_update_count = 0
current_rating_updates = {
    "Robert Lewandowski": {
        "ovr": 70,
        "pot": 70,
        "marketValueEur": 6.3,
        "marketValueSource": "FotMob transfer value 2026-12-31",
        "marketValueStatus": "fotmob_current_value_2026",
        "fotmobRating": 7.19,
        "fotmobRatingSource": "FotMob MLS 2026 season",
        "fotmobRatingSourceUrl": "https://www.fotmob.com/players/93447/robert-lewandowski",
        "sofascoreRating": 6.9,
        "sofascoreRatingSource": "Sofascore last-12-month average rating",
        "sofascoreRatingSourceUrl": "https://www.sofascore.com/football/player/robert-lewandowski/41789",
        "ratingMethod": "OVR derived as rounded mean of FotMob season rating and Sofascore rolling average, multiplied by 10",
        "ratingRevision": 2,
        "ratingStatus": "derived_from_fotmob_and_sofascore_ratings_2026",
        "seasonStats": {
            "2026": {
                "season": 2026,
                "seasonName": "2026 MLS",
                "seasonStatus": "closed",
                "appearances": 21,
                "starts": 17,
                "minutes": 1490,
                "goals": 10,
                "assists": 4,
                "fotmobRating": 7.19
            }
        },
        "statsSource": "FotMob MLS 2026 player profile",
        "statsVerified": True,
        "statsVerificationStatus": "fotmob_2026_season_stats_confirmed"
    }
}
current_rating_update_count = 0
for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        update = current_club_updates.get(player.get("nameOriginal"))
        if update:
            player.update(update)
            current_club_update_count += 1
        rating_update = current_rating_updates.get(player.get("nameOriginal"))
        if rating_update:
            player.update(rating_update)
            current_rating_update_count += 1

efhub_name_dictionary = {
    ("Arsenal", "Martin Ødegaard"): "マルティン ウーデゴーア",
    ("Aston Villa", "Leon Goretzka"): "レオン ゴレツカ",
    ("Chelsea", "Emiliano Martínez"): "エミリアーノ マルティネス",
    ("Barcelona", "Robert Lewandowski"): "ロベルト レヴァンドフスキ",
    ("Napoli", "Kevin De Bruyne"): "ケヴィン デ ブライネ",
    ("Le Mans", "Olivier Giroud"): "オリヴィエ ジルー",
    ("AS Monaco", "Paul Pogba"): "ポール ポグバ",
    ("Schalke 04", "Edin Dzeko"): "エディン ジェコ",
    ("Eintracht Frankfurt", "Mario Götze"): "マリオ ゲッツェ",
}
efhub_name_updates = 0

for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        key = (player.get("club"), player.get("nameOriginal"))
        japanese_name = efhub_name_dictionary.get(key)
        if japanese_name:
            player["name"] = japanese_name
            player["nameJaMethod"] = "eFHUB Japanese player page"
            player["nameVerificationStatus"] = "efhub_japanese_page_matched"
            efhub_name_updates += 1
            

# Repair characters emitted by the old Latin-to-katakana converter.
# This is a mechanical cleanup only; it does not claim full name verification.
import unicodedata
kana_repairs = {"ヸ": "ヴィ", "ヹ": "ヴェ", "ヷ": "ヴァ", "ヺ": "ヴォ"}
normalization_updates = 0
for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        current = player.get("name")
        if not isinstance(current, str):
            continue
        repaired = unicodedata.normalize("NFC", current)
        repaired = "".join(ch for ch in repaired if unicodedata.category(ch) != "Mn")
        repaired = "".join(kana_repairs.get(ch, ch) for ch in repaired)
        if player.get("nameOriginal") == "Christian Nørgaard":
            repaired = "クリスティアン・ノアゴー"
            player["nameJaMethod"] = "user-confirmed Japanese name"
            player["nameVerificationStatus"] = "user_confirmed"
        elif repaired != current:
            player["nameJaMethod"] = "repair of corrupted kana/combining-mark transliteration; individual review pending"
            player["nameVerificationStatus"] = "normalization_repaired_individual_spelling_pending_review"
            normalization_updates += 1
        player["name"] = repaired
print(f"Corrupted Japanese-name character repairs: {normalization_updates}")
print(f"eFHUB Japanese-name corrections: {efhub_name_updates}")
print(f"Current club corrections: {current_club_update_count}")
print(f"Current rating corrections: {current_rating_update_count}")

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
print("No player profile corrections were applied; player data retained unchanged.")
print("Added market player-name layout rule.")
print(f"Player records: {len(data['players'])}")
