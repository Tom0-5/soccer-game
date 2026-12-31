#!/usr/bin/env python3
"""Import source-backed 11footy season totals from the latest published release.

Downloads the five top-league SQLite assets, aggregates each player's totals
for the two newest seasons, and writes only source-stat metadata. OVR/POT,
market values and age are deliberately untouched.
"""
from __future__ import annotations

import argparse
import json
import lzma
import sqlite3
import tempfile
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
STATE = ROOT / "docs" / "european-player-season-stats-import.json"
REPORT = ROOT / "docs" / "european-player-season-stats-import.md"
RELEASE_API = "https://api.github.com/repos/fm-devlab/11footy-dataset/releases/latest"
ASSETS = {
    "Premier League": "england.premier-league.db.xz",
    "La Liga": "spain.la-liga.db.xz",
    "Bundesliga": "germany.bundesliga.db.xz",
    "Serie A": "italy.serie-a.db.xz",
    "Ligue 1": "france.ligue-1.db.xz",
}
LEAGUES = set(ASSETS)


def get_latest_release() -> dict:
    req = urllib.request.Request(
        RELEASE_API,
        headers={"User-Agent": "soccer-game-stats-import", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=45) as response:
        release = json.load(response)
    if release.get("draft") or release.get("prerelease") or not release.get("tag_name"):
        raise RuntimeError("GitHub latest-release API did not return a stable published release")
    available = {asset.get("name") for asset in release.get("assets", [])}
    missing = sorted(set(ASSETS.values()) - available)
    if missing:
        raise RuntimeError(
            f"Latest release {release['tag_name']} is missing required league assets: {', '.join(missing)}"
        )
    return release


def download_db(base_url: str, asset: str, path: Path) -> None:
    """Download an XZ-compressed SQLite asset, decompress it and validate its header."""
    req = urllib.request.Request(base_url + asset, headers={"User-Agent": "soccer-game-stats-import"})
    compressed = path.with_suffix(path.suffix + ".xz")
    try:
        with urllib.request.urlopen(req, timeout=240) as response, compressed.open("wb") as output:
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
                    f"{asset}: decompressed payload is not a SQLite database; "
                    "check the release asset and compression format"
                )
    finally:
        compressed.unlink(missing_ok=True)


def league_stats(base_url: str, league: str, asset: str) -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "league.sqlite"
        download_db(base_url, asset, db_path)
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            seasons = con.execute(
                "SELECT season_id, season, name, status FROM seasons "
                "ORDER BY season DESC, season_id DESC LIMIT 2"
            ).fetchall()
            result = {}
            for season_id, season_year, season_name, status in seasons:
                rows = con.execute(
                    """
                    SELECT player_id,
                           SUM(appearances), SUM(starts), SUM(minutes),
                           SUM(goals), SUM(assists), SUM(shots),
                           SUM(key_passes), SUM(saves), SUM(goals_conceded)
                    FROM player_season_totals
                    WHERE season_id = ?
                    GROUP BY player_id
                    """,
                    (season_id,),
                ).fetchall()
                for row in rows:
                    pid = str(row[0])
                    result.setdefault(pid, {})[str(season_year)] = {
                        "season": int(season_year),
                        "seasonName": season_name,
                        "seasonStatus": status,
                        "appearances": int(row[1] or 0),
                        "starts": int(row[2] or 0),
                        "minutes": int(row[3] or 0),
                        "goals": int(row[4] or 0),
                        "assists": int(row[5] or 0),
                        "shots": int(row[6] or 0),
                        "keyPasses": int(row[7] or 0),
                        "saves": int(row[8] or 0),
                        "goalsConceded": int(row[9] or 0),
                    }
            return result
        finally:
            con.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-import even if the latest release was already imported")
    args = parser.parse_args()

    release = get_latest_release()
    tag = release["tag_name"]
    published = release.get("published_at", "")
    existing = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    if not args.force and existing.get("release_tag") == tag:
        print(f"No new 11footy release: {tag} was already imported; skipping large database downloads.")
        return

    base_url = f"https://github.com/fm-devlab/11footy-dataset/releases/download/{tag}/"
    raw = INDEX.read_text(encoding="utf-8")
    marker = "const EMBEDDED_MARKET_DATA = "
    end_marker = ";let REAL_MARKET_POOL"
    start = raw.index(marker) + len(marker)
    end = raw.index(end_marker, start)
    data = json.loads(raw[start:end])
    players = data.get("players", data)

    all_stats = {}
    for league, asset in ASSETS.items():
        print(f"Downloading {league}: {asset} ({tag})")
        all_stats[league] = league_stats(base_url, league, asset)

    counts = Counter()
    for player in players:
        league = player.get("league")
        if league not in LEAGUES:
            continue
        stats = all_stats[league].get(str(player.get("playerId", "")))
        if not stats:
            counts[f"{league}:no_match"] += 1
            continue
        player["seasonStats"] = stats
        player["statsSource"] = f"11footy {tag}; player_id match; team rows aggregated"
        player["statsVerified"] = True
        counts[f"{league}:matched"] += 1
        counts[f"{league}:seasons"] += len(stats)

    updated = raw[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + raw[end:]
    INDEX.write_text(updated, encoding="utf-8")

    matched_total = sum(v for k, v in counts.items() if k.endswith(":matched"))
    report_lines = [
        "# European player season-statistics import",
        "",
        f"- Dataset: [11footy {tag}](https://github.com/fm-devlab/11footy-dataset/releases/tag/{tag})",
        f"- Release published: {published or 'not provided'}",
        f"- Import executed: {datetime.now(timezone.utc).isoformat()}",
        "- Scope: two newest seasons in each of the five European top leagues",
        f"- Matched embedded players: {matched_total}",
        "",
        "| League | Matched players | Unmatched players | Player-season rows |",
        "|---|---:|---:|---:|",
    ]
    for league in sorted(ASSETS):
        report_lines.append(
            f"| {league} | {counts[f'{league}:matched']} | "
            f"{counts[f'{league}:no_match']} | {counts[f'{league}:seasons']} |"
        )
    report_lines += [
        "",
        "Only source-backed season-stat fields were added: `seasonStats`, `statsSource`, and `statsVerified`.",
        "OVR, POT, marketValueEur, age, and player positions were not changed by this importer.",
        "",
        "A player without a stable player_id match remains unmatched; no name-only fallback is used.",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    STATE.write_text(
        json.dumps(
            {
                "release_tag": tag,
                "release_published_at": published,
                "imported_at": datetime.now(timezone.utc).isoformat(),
                "matched_players": matched_total,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print("\n".join(report_lines))
    print("OVR, POT, marketValueEur, age and positions were not changed.")


if __name__ == "__main__":
    main()
