#!/usr/bin/env python3
import csv
import datetime as dt
import hashlib
import json
import math
import re
import zipfile
from collections import Counter
from io import TextIOWrapper
from pathlib import Path

ROOT = Path(".")
SNAPSHOT = dt.date(2026, 11, 10)
GENERATED = dt.date(2026, 12, 30)
LEAGUES = [
    ("england.premier-league.csv.zip", "Premier League", 20, 74),
    ("spain.la-liga.csv.zip", "La Liga", 20, 73),
    ("germany.bundesliga.csv.zip", "Bundesliga", 18, 72),
    ("italy.serie-a.csv.zip", "Serie A", 20, 71),
    ("france.ligue-1.csv.zip", "Ligue 1", 18, 70),
]

def read_table(zf, table_name):
    wanted = table_name.lower() + ".csv"
    matches = [n for n in zf.namelist() if n.lower().split("/")[-1] == wanted]
    if not matches:
        raise RuntimeError(f"{wanted} missing from {zf.filename}")
    with zf.open(matches[0]) as raw:
        return list(csv.DictReader(TextIOWrapper(raw, encoding="utf-8-sig", newline="")))

players_zip = zipfile.ZipFile("players.csv.zip")
player_rows = read_table(players_zip, "players")
player_by_id = {
    str(p.get("player_id", "")).strip(): p
    for p in player_rows
    if str(p.get("player_id", "")).strip()
}

all_players = []
club_counts = {}
team_counts = {}
league_counts = {}
excluded_age_records = []
for archive, league_name, expected_teams, league_base in LEAGUES:
    zf = zipfile.ZipFile(archive)
    competitions = read_table(zf, "competitions")
    seasons = read_table(zf, "seasons")
    matches = read_table(zf, "matches")
    teams = read_table(zf, "teams")

    normalize = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    competition_ids = {
        str(c["competition_id"])
        for c in competitions
        if normalize(c.get("name")) == normalize(league_name)
    }
    season_ids = {
        str(s["season_id"])
        for s in seasons
        if str(s.get("competition_id") or "") in competition_ids
        and str(s.get("season") or "") == "2026"
    }
    if not season_ids:
        raise RuntimeError(f"No 2026/27 season rows for {league_name}")

    team_ids = set()
    for match in matches:
        if str(match.get("season_id") or "") in season_ids:
            for field in ("home_team_id", "away_team_id"):
                if match.get(field):
                    team_ids.add(str(match[field]))
    if len(team_ids) != expected_teams:
        raise RuntimeError(f"{league_name}: expected {expected_teams} teams, got {len(team_ids)}")

    teams_by_id = {
        str(t["team_id"]): t for t in teams
        if str(t.get("team_id") or "") in team_ids
    }
    if len(teams_by_id) != expected_teams:
        raise RuntimeError(f"{league_name}: team directory count mismatch")

    league_players = []
    for player_id, p in player_by_id.items():
        team_id = str(p.get("current_team_id") or "").strip()
        if team_id not in team_ids:
            continue
        name = (p.get("name") or p.get("short_name") or "").strip()
        if not name:
            continue
        birth = (p.get("birth_date") or "").strip()
        try:
            dob = dt.date.fromisoformat(birth)
            age = GENERATED.year - dob.year - ((GENERATED.month, GENERATED.day) < (dob.month, dob.day))
        except Exception:
            age = 24
        if age > 45 or age < 16:
            excluded_age_records.append({
                "playerId": player_id,
                "name": name,
                "age": age,
                "club": (teams_by_id[team_id].get("name") or "").strip(),
                "league": league_name
            })
            continue

        group = (p.get("usual_position_group") or "").strip().lower()
        if "goal" in group or group in {"gk", "keeper"}:
            pos = "GK"
        elif "def" in group or "back" in group:
            pos = "DF"
        elif "mid" in group:
            pos = "MF"
        elif "forw" in group or "attack" in group or "strik" in group:
            pos = "FW"
        else:
            pos = "MF"

        seed = int(hashlib.sha256(player_id.encode("utf-8")).hexdigest()[:8], 16)
        ovr = max(60, min(91, league_base + (seed % 17) - 8))
        youth_bonus = 10 if age <= 19 else 8 if age <= 21 else 6 if age <= 23 else 4 if age <= 25 else 2 if age <= 27 else 0
        pot = min(96, ovr + youth_bonus)
        age_factor = 1.28 if age <= 21 else 1.12 if age <= 23 else 1.0 if age <= 30 else 0.78 if age >= 34 else 0.9
        value = round(math.exp((ovr - 70) / 6) * 0.9 * age_factor, 2)
        team = teams_by_id[team_id]
        league_players.append({
            "name": name,
            "club": (team.get("name") or "").strip(),
            "league": league_name,
            "pos": pos,
            "age": age,
            "ovr": ovr,
            "pot": pot,
            "marketValueEur": value,
            "shirtNumber": "",
            "playerId": player_id,
            "sourceTeamAsOf": (p.get("team_as_of") or "").strip(),
            "source": "11footy 2026-11-10 snapshot; OVR/POT/value estimated for game"
        })

    seen = set()
    deduped = []
    for player in league_players:
        key = (player["club"].casefold(), player["name"].casefold())
        if key not in seen:
            seen.add(key)
            deduped.append(player)
    counts = Counter(p["club"] for p in deduped)
    missing = sorted(set(t.get("name", "") for t in teams_by_id.values()) - set(counts))
    if missing:
        raise RuntimeError(f"{league_name}: no player rows for clubs {missing}")
    league_counts[league_name] = len(deduped)
    club_counts[league_name] = dict(sorted(counts.items()))
    team_counts[league_name] = len(teams_by_id)
    all_players.extend(deduped)

player_id_seen = set()
for player in all_players:
    pid = player["playerId"]
    if pid in player_id_seen:
        raise RuntimeError(f"Duplicate player ID across leagues: {pid}")
    player_id_seen.add(pid)

pool = {
    "schemaVersion": 2,
    "season": "2026/27",
    "source": "11footy football dataset",
    "sourceUrl": "https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10",
    "sourceRelease": "11footy-2026-11-10",
    "sourceLicense": "CC BY-NC 4.0; credit 11footy; non-commercial use only",
    "snapshotDate": SNAPSHOT.isoformat(),
    "generatedDate": GENERATED.isoformat(),
    "method": "2026/27 competition team IDs joined to players.current_team_id in the same release; OVR/POT/market value estimated for game",
    "teamCounts": team_counts,
    "clubCounts": club_counts,
    "counts": league_counts,
    "totalPlayers": len(all_players),
    "excludedAgeRecords": excluded_age_records,
    "players": all_players
}

html_path = ROOT / "index.html"
html = html_path.read_text(encoding="utf-8")
marker = "const EMBEDDED_MARKET_DATA = "
start = html.index(marker) + len(marker)
pool_decl = html.find("let REAL_MARKET_POOL", start)
data_end = html.rfind(";", start, pool_decl)
if pool_decl < 0 or data_end < 0:
    raise RuntimeError("Could not find the end of EMBEDDED_MARKET_DATA")
suffix = html[data_end:]
original = json.loads(html[start:data_end])

domestic = [
    p for p in original["players"]
    if p.get("league") in {"J1", "J2", "J3"}
]
combined = domestic + all_players
seen = set()
deduped = []
for p in combined:
    key = (
        str(p.get("league", "")),
        str(p.get("club", "")).casefold(),
        str(p.get("name", "")).casefold()
    )
    if key not in seen:
        seen.add(key)
        deduped.append(p)

counts = {
    "J1": sum(p["league"] == "J1" for p in deduped),
    "J2": sum(p["league"] == "J2" for p in deduped),
    "J3": sum(p["league"] == "J3" for p in deduped),
    "PremierLeague": sum(p["league"] == "Premier League" for p in deduped),
    "LaLiga": sum(p["league"] == "La Liga" for p in deduped),
    "Bundesliga": sum(p["league"] == "Bundesliga" for p in deduped),
    "SerieA": sum(p["league"] == "Serie A" for p in deduped),
    "Ligue1": sum(p["league"] == "Ligue 1" for p in deduped)
}
counts["JLeague"] = counts["J1"] + counts["J2"] + counts["J3"]
counts["EuropeTop5"] = sum(counts[k] for k in ["PremierLeague", "LaLiga", "Bundesliga", "SerieA", "Ligue1"])
counts["total"] = len(deduped)

embedded = {
    "schemaVersion": 2,
    "exportedAt": pool["generatedDate"] + "T00:00:00Z",
    "season": pool["season"],
    "snapshotDate": pool["snapshotDate"],
    "counts": counts,
    "sources": [{
        "name": "11footy football dataset",
        "release": pool["sourceRelease"],
        "url": pool["sourceUrl"],
        "license": pool["sourceLicense"],
        "changes": "European player pool added; OVR/POT and market values are game estimates."
    }],
    "excludedAgeRecords": excluded_age_records,
    "players": deduped
}
html = html[:start] + json.dumps(embedded, ensure_ascii=False, separators=(",", ":")) + suffix

replacements = [
    ('<span>移籍市場（J1・J2・J3／プレミアリーグ）</span>', '<span>移籍市場（J1・J2・J3／欧州5大リーグ）</span>'),
    (
        '<option value="Premier League">プレミアリーグ</option>',
        '<option value="Premier League">プレミアリーグ</option>\n'
        '<option value="La Liga">ラ・リーガ</option>\n'
        '<option value="Bundesliga">ブンデスリーガ</option>\n'
        '<option value="Serie A">セリエA</option>\n'
        '<option value="Ligue 1">リーグ・アン</option>'
    ),
    (
        "  const allowed = new Set(['J1', 'J2', 'J3', 'Premier League']);",
        "  const allowed = new Set(['J1', 'J2', 'J3', 'Premier League', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']);"
    )
]
for old, new in replacements:
    if old not in html:
        raise RuntimeError("Expected HTML fragment not found: " + old[:100])
    html = html.replace(old, new, 1)

# Keep the sort hint but remove stale external-network and game-estimate explanatory copy.
old_paragraph = re.compile(
    r'<p style="margin-top:4px;color:var\(--text-muted\);font-size:12px;">'
    r'列名をクリックすると「昇順 → 降順 → 指定なし」に切り替わります。.*?</p>'
)
html, n = old_paragraph.subn(
    '<p style="margin-top:4px;color:var(--text-muted);font-size:12px;">列名をクリックすると「昇順 → 降順 → 指定なし」に切り替わります。</p>',
    html,
    count=1
)
if n != 1:
    raise RuntimeError("Could not simplify market helper paragraph")

old_counts = """  const counts = {
    J1: players.filter(p => p.league === 'J1').length,
    J2: players.filter(p => p.league === 'J2').length,
    J3: players.filter(p => p.league === 'J3').length,
    PremierLeague: players.filter(p => p.league === 'Premier League').length
  };
  counts.JLeague = counts.J1 + counts.J2 + counts.J3;
  counts.total = players.length;"""
new_counts = """  const counts = {
    J1: players.filter(p => p.league === 'J1').length,
    J2: players.filter(p => p.league === 'J2').length,
    J3: players.filter(p => p.league === 'J3').length,
    PremierLeague: players.filter(p => p.league === 'Premier League').length,
    LaLiga: players.filter(p => p.league === 'La Liga').length,
    Bundesliga: players.filter(p => p.league === 'Bundesliga').length,
    SerieA: players.filter(p => p.league === 'Serie A').length,
    Ligue1: players.filter(p => p.league === 'Ligue 1').length
  };
  counts.JLeague = counts.J1 + counts.J2 + counts.J3;
  counts.EuropeTop5 = counts.PremierLeague + counts.LaLiga + counts.Bundesliga + counts.SerieA + counts.Ligue1;
  counts.total = players.length;"""
if old_counts not in html:
    raise RuntimeError("Could not update export JSON counts")
html = html.replace(old_counts, new_counts, 1)

status_pattern = re.compile(
    r'  const counts = EMBEDDED_MARKET_DATA\.counts;\n'
    r'  const status = document\.getElementById\(\x27marketDataStatus\x27\);\n'
    r'  if \(status\) \{.*?\n  \}\n\}',
    re.S
)
status_replacement = """  const counts = EMBEDDED_MARKET_DATA.counts;
  const status = document.getElementById('marketDataStatus');
  if (status) {
    status.innerHTML =
      `国内 J1/J2/J3 ${counts.JLeague.toLocaleString()}人 / ` +
      `プレミア ${counts.PremierLeague.toLocaleString()}人 / ラ・リーガ ${counts.LaLiga.toLocaleString()}人 / ` +
      `ブンデス ${counts.Bundesliga.toLocaleString()}人 / セリエA ${counts.SerieA.toLocaleString()}人 / ` +
      `リーグ・アン ${counts.Ligue1.toLocaleString()}人。合計 ${REAL_MARKET_POOL.length.toLocaleString()}人。` +
      ` 出典: <a href="https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10" target="_blank" rel="noopener noreferrer">11footy</a>（<a href="https://creativecommons.org/licenses/by-nc/4.0/" target="_blank" rel="noopener noreferrer">CC BY-NC 4.0</a>・非営利利用のみ。欧州選手のOVR/POT・市場価値はゲーム用推定値。所属スナップショットは2026-11-10）。`;
  }
}"""
html, n = status_pattern.subn(status_replacement, html, count=1)
if n != 1:
    raise RuntimeError("Could not update market attribution status")

html_path.write_text(html, encoding="utf-8")
print("FINAL_COUNTS", json.dumps(counts, ensure_ascii=False))
print("TEAMS", json.dumps(team_counts, ensure_ascii=False))
print("EXCLUDED_AGE_RECORDS", len(excluded_age_records))
print("HTML_BYTES", html_path.stat().st_size)
