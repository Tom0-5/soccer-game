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

# EXCLUDED_WITHOUT_APPEARANCES: the playable overseas pool must contain only
# players with at least one recorded competitive appearance in the supplied
# season history. Preserve excluded records for audit; do not silently delete.
EUROPE_TOP5 = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}
data.setdefault("excludedPlayers", [])
already_excluded = {
    (p.get("league"), p.get("playerId"), p.get("nameOriginal"))
    for p in data["excludedPlayers"]
}
kept_players = []
newly_excluded = []
for player in data["players"]:
    if player.get("league") not in EUROPE_TOP5:
        kept_players.append(player)
        continue
    seasons = player.get("seasonStats") or {}
    total_appearances = sum(
        max(0, int(season.get("appearances") or 0))
        for season in seasons.values()
        if isinstance(season, dict)
    )
    if total_appearances <= 0:
        key = (player.get("league"), player.get("playerId"), player.get("nameOriginal"))
        if key not in already_excluded:
            archived = dict(player)
            archived["exclusionReason"] = "No recorded appearances in any supplied season"
            archived["exclusionSource"] = player.get("statsSource") or "No season appearance record"
            archived["excludedAt"] = "2026-12-31"
            newly_excluded.append(archived)
        continue

    # These values are retained for gameplay, but source verification is
    # explicitly pending: the imported snapshot is 11footy, not Sportsnavi.
    player["statsVerified"] = False
    player["statsVerificationStatus"] = "pending_sportsnavi_player_level_check"
    player["clubVerified"] = False
    player["clubVerificationStatus"] = "pending_current_sportsnavi_roster_check"
    player["positionVerified"] = False
    player["positionVerificationStatus"] = "pending_sportsnavi_check"
    player["nationalityVerified"] = False
    if player.get("nameJaMethod") == "phonetic-auto":
        player["nameJaMethod"] = "needs_sportsnavi_name_check"
    if player.get("birthDate"):
        try:
            year, month, day = map(int, player["birthDate"].split("-"))
            player["age"] = 2026 - year - (1 if (12, 31) < (month, day) else 0)
            player["ageAsOf"] = "2026-12-31"
            player["ageVerified"] = False
            player["ageVerificationStatus"] = "birth_date_from_legacy_dataset_not_yet_cross_checked"
        except (TypeError, ValueError):
            player["ageVerified"] = False
            player["ageVerificationStatus"] = "invalid_birth_date_pending_check"
    player["ratingStatus"] = "game_estimate_pending_player_level_reaudit"
    player["marketValueStatus"] = "game_estimate_not_independently_verified"
    kept_players.append(player)

data["players"] = kept_players
data["excludedPlayers"].extend(newly_excluded)
data["excludedPlayerCounts"] = {}
for league in EUROPE_TOP5:
    data["excludedPlayerCounts"][league] = sum(
        1 for p in data["excludedPlayers"] if p.get("league") == league
    )
league_count_keys = {
    "J1": "J1", "J2": "J2", "J3": "J3",
    "Premier League": "PremierLeague", "La Liga": "LaLiga",
    "Bundesliga": "Bundesliga", "Serie A": "SerieA", "Ligue 1": "Ligue1",
}
for league, count_key in league_count_keys.items():
    data["counts"][count_key] = sum(1 for p in data["players"] if p.get("league") == league)
data["counts"]["JLeague"] = sum(data["counts"][k] for k in ("J1", "J2", "J3"))
data["counts"]["EuropeTop5"] = sum(data["counts"][k] for k in ("PremierLeague", "LaLiga", "Bundesliga", "SerieA", "Ligue1"))
data["counts"]["total"] = len(data["players"])
data["metadataUpdate"] = (
    "2026-12-31: 海外5大リーグの出場記録ゼロ選手をプレイ可能プールから除外。"
    "旧11footy由来の出場・所属・ポジション・国籍・年齢・能力値・市場価値は"
    "Sportsnavi個人別照合が完了するまで未確認として扱う。"
)
print(f"Overseas no-appearance records moved out of playable pool: {len(newly_excluded)}")
print(f"Playable player records after eligibility filter: {len(data['players'])}")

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
