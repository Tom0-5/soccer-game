#!/usr/bin/env python3
"""Connect the standalone player-name registry to the game without changing other player fields. Name-only integration."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
index_path = root / "index.html"
registry_path = root / "data" / "player-names.json"
runtime_path = root / "data" / "player-names.js"

registry = json.loads(registry_path.read_text(encoding="utf-8"))
players = registry.get("players", [])
if len(players) != 5583:
    raise SystemExit(f"Unexpected name registry size: {len(players)}")

# Convert the existing name-only registry into a browser-loadable script.
mapping = {}
for item in players:
    key = item.get("playerKey")
    display = item.get("displayName")
    if not key or not isinstance(display, str) or not display.strip():
        continue
    mapping[key] = {
        "displayName": display,
        "originalName": item.get("originalName"),
        "sportsnaviName": item.get("sportsnaviName"),
        "daznName": item.get("daznName"),
        "nameSource": item.get("nameSource"),
        "verificationStatus": item.get("verificationStatus"),
    }
runtime_path.write_text(
    "/* Generated from player-names.json; player-name fields only. */\\n"
    "window.PLAYER_NAME_DATA = " + json.dumps(mapping, ensure_ascii=False, separators=(",", ":")) + ";\\n",
    encoding="utf-8",
)

html = index_path.read_text(encoding="utf-8")
script_open = '<script>' + chr(10) + 'const J1_CLUBS'
script_tag = '<script src="./data/player-names.js"></script>\\n'
if script_tag not in html:
    if script_open not in html:
        raise SystemExit("Could not find main application script opening")
    html = html.replace(script_open, script_tag + script_open, 1)

pool_line = "let REAL_MARKET_POOL = EMBEDDED_MARKET_DATA.players.map(p => ({ ...p }));"
apply_block = pool_line + """

// Apply independently maintained display names. No non-name player fields are modified.
(function applyPlayerNameData() {
  const registry = window.PLAYER_NAME_DATA || {};
  for (const player of EMBEDDED_MARKET_DATA.players) {
    const key = [player.league || "", player.club || "", player.shirtNumber ?? "", player.name || ""].join("::");
    const entry = registry[key];
    if (entry && typeof entry.displayName === "string" && entry.displayName.trim()) {
      player.name = entry.displayName.trim();
    }
  }
})();"""
if "function applyPlayerNameData()" not in html:
    if pool_line not in html:
        raise SystemExit("Could not find market pool initialization")
    html = html.replace(pool_line, apply_block, 1)

index_path.write_text(html, encoding="utf-8")
print(f"Connected {len(mapping)} player names; no non-name fields changed.")
