# European player age audit

- Source: 11footy release `11footy-2026-11-10` / `players.csv`
- Age reference date: 2026-12-31
- Embedded records checked: 3450
- Unique source IDs with birth dates: 26007

| League | Records | Match | Mismatch | Missing source birth date/ID |
|---|---:|---:|---:|---:|
| Bundesliga | 599 | 275 | 2 | 322 |
| La Liga | 725 | 299 | 1 | 425 |
| Ligue 1 | 645 | 237 | 1 | 407 |
| Premier League | 699 | 407 | 3 | 289 |
| Serie A | 782 | 355 | 0 | 427 |

## Overall

- Exact age matches: 1573
- Age mismatches: 7
- Missing source birth date or player ID: 1870

This report is audit-only. It does not modify game data. Review mismatches and missing IDs before changing any player age.

Detailed player-level results: `european-player-age-audit.csv`.
