#!/usr/bin/env python3
"""Compare embedded European player ages with 11footy's canonical birth dates.

This is an audit-only tool: it never edits index.html or game ratings.
"""
from __future__ import annotations
import csv, io, json, urllib.request, zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
OUT_CSV = ROOT / "docs" / "european-player-age-audit.csv"
OUT_MD = ROOT / "docs" / "european-player-age-audit.md"
RELEASE = "https://github.com/fm-devlab/11footy-dataset/releases/download/11footy-2026-11-10/players.csv.zip"
AS_OF = date(2026, 12, 31)
LEAGUES = {"Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1"}

def age_on(birth: date, on: date) -> int:
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))

def main() -> None:
    raw = INDEX.read_text(encoding="utf-8")
    start = raw.index("const EMBEDDED_MARKET_DATA = ") + len("const EMBEDDED_MARKET_DATA = ")
    end = raw.index(";let REAL_MARKET_POOL", start)
    embedded = json.loads(raw[start:end])
    players = embedded.get("players", embedded)
    selected = [p for p in players if p.get("league") in LEAGUES]
    request = urllib.request.Request(RELEASE, headers={"User-Agent": "soccer-game-player-audit"})
    with urllib.request.urlopen(request, timeout=90) as response:
        archive = response.read()
    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        member = next(n for n in zf.namelist() if Path(n).name.lower() == "players.csv")
        rows = csv.DictReader(io.TextIOWrapper(zf.open(member), encoding="utf-8-sig", newline=""))
        birth_by_id = {}
        for row in rows:
            pid = (row.get("player_id") or "").strip()
            bday = (row.get("birth_date") or "").strip()
            if pid and bday:
                try:
                    birth_by_id[pid] = date.fromisoformat(bday[:10])
                except ValueError:
                    pass

    fields = ["playerId", "nameOriginal", "name", "league", "club", "gameAge", "sourceBirthDate", "calculatedAge", "ageDelta", "status"]
    results = []
    league_stats = defaultdict(Counter)
    for p in selected:
        pid = str(p.get("playerId", "")).strip()
        birth = birth_by_id.get(pid)
        calculated = age_on(birth, AS_OF) if birth else None
        game_age = p.get("age")
        if not pid:
            status = "missing_player_id"
        elif not birth:
            status = "missing_source_birth_date_or_id"
        elif str(game_age).isdigit() and int(game_age) == calculated:
            status = "match"
        else:
            status = "age_mismatch"
        league = p.get("league", "unknown")
        league_stats[league]["total"] += 1
        league_stats[league][status] += 1
        results.append({
            "playerId": pid, "nameOriginal": p.get("nameOriginal", ""),
            "name": p.get("name", ""), "league": league, "club": p.get("club", ""),
            "gameAge": game_age, "sourceBirthDate": birth.isoformat() if birth else "",
            "calculatedAge": calculated if calculated is not None else "",
            "ageDelta": int(game_age) - calculated if calculated is not None and str(game_age).isdigit() else "",
            "status": status,
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    lines = [
        "# European player age audit",
        "",
        f"- Source: 11footy release `11footy-2026-11-10` / `players.csv`",
        f"- Age reference date: {AS_OF.isoformat()}",
        f"- Embedded records checked: {len(results)}",
        f"- Unique source IDs with birth dates: {len(birth_by_id)}",
        "",
        "| League | Records | Match | Mismatch | Missing source birth date/ID |",
        "|---|---:|---:|---:|---:|",
    ]
    for league in sorted(league_stats):
        c = league_stats[league]
        lines.append(f"| {league} | {c['total']} | {c['match']} | {c['age_mismatch']} | {c['missing_source_birth_date_or_id'] + c['missing_player_id']} |")
    total = Counter()
    for c in league_stats.values():
        total.update(c)
    lines += [
        "",
        f"## Overall",
        "",
        f"- Exact age matches: {total['match']}",
        f"- Age mismatches: {total['age_mismatch']}",
        f"- Missing source birth date or player ID: {total['missing_source_birth_date_or_id'] + total['missing_player_id']}",
        "",
        "This report is audit-only. It does not modify game data. Review mismatches and missing IDs before changing any player age.",
        "",
        "Detailed player-level results: `european-player-age-audit.csv`.",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
