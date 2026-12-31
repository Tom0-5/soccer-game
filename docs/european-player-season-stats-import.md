# European player season-statistics import

- Dataset: [11footy 11footy-2026-11-10](https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10)
- Release published: 2026-11-11T00:13:37Z
- Import executed: 2026-12-31T03:37:59.100319+00:00
- Scope: two newest seasons in each of the five European top leagues
- Matched embedded players: 3228

| League | Matched players | Unmatched players | Player-season rows |
|---|---:|---:|---:|
| Bundesliga | 556 | 43 | 854 |
| La Liga | 701 | 24 | 1082 |
| Ligue 1 | 607 | 38 | 902 |
| Premier League | 620 | 79 | 972 |
| Serie A | 744 | 38 | 1139 |

Only source-backed season-stat fields were added: `seasonStats`, `statsSource`, and `statsVerified`.
OVR, POT, marketValueEur, age, and player positions were not changed by this importer.

A player without a stable player_id match remains unmatched; no name-only fallback is used.
