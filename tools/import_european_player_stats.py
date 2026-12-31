#!/usr/bin/env python3
"""Import source-backed 11footy season totals into embedded European player records.

Downloads the five league databases from the pinned 2026-11-10 release,
aggregates player totals across teams for the two newest seasons, and writes
only source-stat metadata to index.html. Existing OVR/POT/market values are
left untouched.
"""
from __future__ import annotations
import json, lzma, os, sqlite3, tempfile, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
TAG = "11footy-2026-11-10"
ASSETS = {
    "Premier League": "england.premier-league.db.xz",
    "La Liga": "spain.la-liga.db.xz",
    "Bundesliga": "germany.bundesliga.db.xz",
    "Serie A": "italy.serie-a.db.xz",
    "Ligue 1": "france.ligue-1.db.xz",
}
BASE = f"https://github.com/fm-devlab/11footy-dataset/releases/download/{TAG}/"

def download_db(asset: str, path: Path) -> None:
    """Download an XZ-compressed SQLite asset and write the decompressed DB."""
    req = urllib.request.Request(BASE + asset, headers={"User-Agent": "soccer-game-stats-import"})
    compressed = path.with_suffix(path.suffix + ".xz")
    try:
        with urllib.request.urlopen(req, timeout=180) as response, compressed.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
        with lzma.open(compressed, "rb") as source, path.open("wb") as output:
            while True:
                chunk = source.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
        with path.open("rb") as db_file:
            if db_file.read(16) != b"SQLite format 3\\x00":
                raise RuntimeError(
                    f"{asset}: downloaded/decompressed payload is not a SQLite database; "
                    "check the release asset URL and compression format"
                )
    finally:
        compressed.unlink(missing_ok=True)

def league_stats(league: str, asset: str) -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "league.sqlite"
        download_db(asset, db_path)
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            seasons = con.execute(
                "SELECT season_id, season, name, status FROM seasons ORDER BY season DESC, season_id DESC LIMIT 2"
            ).fetchall()
            result = {}
            for season_id, season_year, season_name, status in seasons:
                rows = con.execute("""
                    SELECT player_id,
                           SUM(appearances), SUM(starts), SUM(minutes),
                           SUM(goals), SUM(assists), SUM(shots),
                           SUM(key_passes), SUM(saves), SUM(goals_conceded)
                    FROM player_season_totals
                    WHERE season_id = ?
                    GROUP BY player_id
                """, (season_id,)).fetchall()
                for row in rows:
                    pid = str(row[0])
                    result.setdefault(pid, {})[str(season_year)] = {
                        "season": int(season_year), "seasonName": season_name,
                        "seasonStatus": status,
                        "appearances": int(row[1] or 0), "starts": int(row[2] or 0),
                        "minutes": int(row[3] or 0), "goals": int(row[4] or 0),
                        "assists": int(row[5] or 0), "shots": int(row[6] or 0),
                        "keyPasses": int(row[7] or 0), "saves": int(row[8] or 0),
                        "goalsConceded": int(row[9] or 0),
                    }
            return result
        finally:
            con.close()

def main() -> None:
    raw = INDEX.read_text(encoding="utf-8")
    marker = "const EMBEDDED_MARKET_DATA = "
    end_marker = ";let REAL_MARKET_POOL"
    start = raw.index(marker) + len(marker)
    end = raw.index(end_marker, start)
    data = json.loads(raw[start:end])
    players = data.get("players", data)
    all_stats = {}
    for league, asset in ASSETS.items():
        all_stats[league] = league_stats(league, asset)

    counts = Counter()
    for player in players:
        league = player.get("league")
        if league not in ASSETS:
            continue
        stats = all_stats[league].get(str(player.get("playerId", "")))
        if not stats:
            counts[f"{league}:no_match"] += 1
            continue
        player["seasonStats"] = stats
        player["statsSource"] = f"11footy {TAG}; player_id match; team rows aggregated"
        player["statsVerified"] = True
        counts[f"{league}:matched"] += 1
        counts[f"{league}:seasons"] += sum(len(v) for v in [stats.values()])

    updated = raw[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + raw[end:]
    INDEX.write_text(updated, encoding="utf-8")
    print("11footy season-stat import")
    for key in sorted(counts):
        print(f"{key}: {counts[key]}")
    print(f"European players with source season stats: {sum(v for k,v in counts.items() if k.endswith(':matched'))}")
    print("OVR, POT, marketValueEur and age were not changed by this importer.")

if __name__ == "__main__":
    main()
