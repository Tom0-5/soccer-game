# Player database audit — 2026-12-30

Scope: embedded `EMBEDDED_MARKET_DATA.players` in `index.html`. This is a structural and distribution audit, not a claim that player ratings have been independently verified against match footage or statistics.

## Confirmed counts

| League | Players |
|---|---:|
| J1 | 778 |
| J2 | 700 |
| J3 | 655 |
| Premier League | 699 |
| La Liga | 725 |
| Bundesliga | 599 |
| Serie A | 782 |
| Ligue 1 | 645 |
| **Total** | **5,583** |

## Confirmed data-quality issues

1. **Detailed position coverage is incomplete.** J2 (700/700) and J3 (655/655) have only broad position labels. The European top-five league records likewise lack `mainPosition` and `subPositions` for all players. J1 has a mixture of Football LAB depth-chart-derived roles and broad registration-category fallbacks. Do not infer detailed roles from GK/DF/MF/FW alone.
2. **European market values and OVR are inconsistent.** Correlation between OVR and market value is 0.864 in the Premier League, 0.366 in La Liga, 0.528 in Bundesliga, 0.640 in Serie A, and 0.349 in Ligue 1. These are diagnostic correlations, not proof of an individual player's correct value.
3. **Extreme OVR concentration exists outside the Premier League.** Counts at OVR 99 or higher: La Liga 50/725, Bundesliga 40/599, Serie A 47/782, Ligue 1 39/645, Premier League 0/699.
4. **Potential values above 100 are widespread in those same leagues.** La Liga 147, Bundesliga 115, Serie A 155, Ligue 1 130. The current scale therefore does not distinguish exceptional potential cleanly.
5. **Market-value source coverage differs sharply.** All 699 Premier League records have a manual-review source label; La Liga has 716, Bundesliga 593, Serie A 777, Ligue 1 639 with 11footy-estimate labels. All 2,133 J-League records lack a `marketValueSource` field.
6. **Nationality is unverified for 3,409/3,450 European players.** This is a major metadata gap and should not be silently guessed from names.
7. **Age anomalies exist in the embedded pool.** The J2 data includes 山本 英臣 at 46 and J3 includes 三浦 知良 at 59. These may be legitimate veteran records, so they must not be automatically discarded.
8. **Individual attribute vectors are not present as a consistent player-level dataset.** The records primarily expose OVR/POT and position labels; do not manufacture pace/shooting/passing/etc. as if they were sourced facts.

## Valuation formula currently in the application

`calcValue` starts from `marketValueEur`, applies age/performance/award factors, and multiplies by `GAME_ECONOMY_MULTIPLIER = 10`. If the base value is absent, it estimates from OVR and potential. Transfer fee is then `calcValue(p) * 1.16` with an age adjustment. This means the displayed game value is not the raw source-market value.

## Required next work

- Build a traceable player-level rating source table before changing OVR/POT in bulk.
- Re-rate each league on one shared scale, with explicit top-tier anchors and league-relative competition strength; avoid assigning OVR 99 to ordinary first-team players.
- Reconcile market values against age, contract/role, recent performance, and comparable players; preserve raw source value separately from in-game adjusted value.
- Add detailed positions only from verified match/depth-chart evidence; retain broad registration labels where evidence is missing.
- Validate roster/club/identity duplicates and keep veteran age records unless source evidence shows an error.
- Test market affordability against starting budgets, season rewards, and match income after recalibrating values. Keep the original base season reward intact; only tune the rank bonus if required.

## Tooling

`scripts/audit-player-data.mjs` produces a fresh structural report from the embedded dataset. Run it with Node.js; it does not alter game data.


## Follow-up finding: OVR 99 default-value cluster (2026-12-31)

A player-level inspection of all OVR 99 records found a repeated pattern in the four non-PL European leagues: exactly 105 players are recorded as age 24, OVR 99 and POT 105 (La Liga 34, Bundesliga 20, Serie A 26, Ligue 1 25; Premier League 0). This concentration, alongside identical league-level market-value values among many of these records, is a strong sign of a fallback/default or generated-rating artifact rather than 105 independently verified elite players. Some records may genuinely belong in this group, so do not mass-edit them solely from this pattern.

The OVR 99 records also include players across all positions and levels, including reserve/young players and veteran players. This reinforces that OVR 99 is not currently a reliable distinction of world-class ability in these four leagues. The new audit script reports the OVR 99 age distribution and the age-24/OVR-99/POT-105 cluster by league.

Action required before bulk correction: retrieve the 11footy release data and join player_season_totals by player_id and season/team. Compare appearances, starts, minutes, goals, assists and position context. Confirm player age from birth date. Recalculate OVR/POT with one shared scale; retain evidence and avoid changing individual records from the cluster heuristic alone.


## Follow-up finding: age 24 concentration across European leagues (2026-12-31)

A full age-frequency count of the embedded European player pool shows an extreme concentration at age 24. Premier League: 326/699 (46.6%); La Liga: 443/725 (61.1%); Bundesliga: 341/599 (56.9%); Serie A: 455/782 (58.2%); Ligue 1: 427/645 (66.2%). This is not limited to the OVR 99 cluster. The 105 players with age 24, OVR 99 and POT 105 also share one identical marketValueEur value within each league: La Liga €22.52M (34), Bundesliga €18.13M (20), Serie A €14.51M (26), Ligue 1 €11.59M (25).

The data loader currently normalizes missing ages with `Number(player.age) || 24`, but this alone does not prove the source of the concentration: the embedded records already contain the value 24. The exact upstream transformation that populated these values has not yet been identified. Treat age 24 as a suspected placeholder/default artifact for bulk-audit purposes, not as proof that every affected player's real age is unknown. Do not mass-change ages or ratings until birth dates or source records can be matched by stable player ID.


## Follow-up finding: missing birth-date provenance (2026-12-31)

The published 11footy schema defines `players.birth_date` and states that player identity is joined by global `player_id`. The embedded game records preserve `playerId`, but none of the 3,450 European records contains a birth-date field or an age-source field. Thus the current embedded pool cannot distinguish a verified age from an age fallback. In the current embedded pool, 1,992/3,450 European players (57.7%) are age 24; examples include Bruno Fernandes and Cole Palmer, whose real ages are not 24. This is strong evidence that age was defaulted or incorrectly derived during the import/build step, but it does not establish whether 11footy's `birth_date` itself is missing. The correct next step is to join the source `players` table by `player_id`, calculate age from `birth_date` as of a declared reference date, and preserve a `birthDateSource`/`ageAsOf` field. If the source birth date is NULL, keep age unknown rather than silently assigning 24.

The audit script now reports missing birth-date provenance and the subset of age-24 records without it. This is a structural check on the embedded records; it does not pretend to verify source birth dates before the source file is imported.

## Verified progress checkpoint (2026-12-31)

This section separates repository-verified facts from work that is only prepared but not yet executed. It supersedes any earlier conversational claim that an import or production-data correction is complete unless a committed output file is present.

### Verified from the embedded game data and audit report

- The embedded player pool contains 5,583 records: J1 778, J2 700, J3 655, Premier League 699, La Liga 725, Bundesliga 599, Serie A 782, Ligue 1 645.
- Detailed position coverage is incomplete. J2 and J3 have broad position labels only; European records lack the `mainPosition`/`subPositions` detail required for reliable fine-grained selection.
- European OVR distributions are inconsistent across leagues. OVR 99+ counts are La Liga 50, Bundesliga 40, Serie A 47, Ligue 1 39 and Premier League 0. POT above 100 counts are La Liga 147, Bundesliga 115, Serie A 155 and Ligue 1 130.
- The embedded European pool has a strong age-24 concentration: Premier League 326/699, La Liga 443/725, Bundesliga 341/599, Serie A 455/782, Ligue 1 427/645 (1,992/3,450 overall).
- The age-24 / OVR-99 / POT-105 cluster contains 105 records: La Liga 34, Bundesliga 20, Serie A 26, Ligue 1 25. Within each league these records share one marketValueEur value. This is an anomaly signal, not proof that each individual record is wrong.
- The application contains a missing-age fallback `Number(player.age) || 24`. This does not by itself explain the age concentration because the embedded records already contain age 24.
- The current valuation formula applies age/performance/award factors and the economy multiplier to the base market value; transfer fees then apply an additional multiplier and age adjustment. Displayed game value must not be confused with raw source value.

### Tooling present on the audit branch, not proof of completed data import

- `tools/audit_european_player_ages.py` is an audit-only script intended to join embedded `playerId` values to 11footy `players.csv` birth dates and write CSV/Markdown comparison reports. Its presence does not prove that the download succeeded or that an audit report was generated.
- `tools/import_european_player_stats.py` is an importer intended to retrieve two seasons of 11footy player season totals for the five European leagues and add `seasonStats`, `statsSource` and `statsVerified` metadata. Its presence does not prove the source files were downloaded, the IDs matched, or any statistics were written to the production branch.
- The age-audit and stats-import GitHub Actions workflows are present on `player-data-rebuild-audit`. Their presence is not evidence of a successful workflow run.

### Not verified; do not represent as completed

- No committed `docs/european-player-age-audit.csv` or `docs/european-player-age-audit.md` output was found in the inspected audit-branch files. Therefore the previously stated result of 1,580 birth-date matches and 7 corrected ages is not treated as verified here.
- No committed player-season-statistics import output was found, and no evidence was obtained that the stats importer ran successfully.
- No production `main`-branch change was made by this checkpoint. The age, OVR, POT, market values and detailed positions in production must be treated as unchanged.
- The age-audit script's configured release asset URL and the stats importer's release asset names still require a successful real workflow run before they can be treated as validated download paths.

### Safe next steps

1. Run the age audit workflow and inspect its actual logs and generated CSV. Correct any asset URL, schema, or ID-format issue exposed by the run.
2. Run the season-statistics importer only after validating all five database assets and schema assumptions; record per-league matched and unmatched counts.
3. Review the resulting source evidence before editing player ages, OVR, POT or market values. Keep raw source facts separate from game balancing values.
4. Only promote verified, tested changes to `main`; preserve the existing base season reward and unrelated game behavior.

## Workflow execution evidence and importer correction (2026-12-31)

### Age audit: successfully executed

GitHub Actions run `52888391654` for commit `43d882e8044e80461b44ec5c2a500d5bfeae4063` completed successfully. The generated outputs `docs/european-player-age-audit.md` and `docs/european-player-age-audit.csv` are committed on this audit branch.

Verified results from the generated report:
- 3,450 European embedded player records checked.
- 1,573 exact age matches.
- 7 age mismatches, all with the game age one year lower than the age calculated from the source birth date as of 2026-12-31.
- 1,870 records have no matched source birth date or player ID. In the generated CSV, all 1,870 are age 24.
- League mismatch counts: Premier League 3, La Liga 1, Bundesliga 2, Serie A 0, Ligue 1 1.

The seven mismatches are Calvin Bassey (26→27), Max Dowman (16→17), Leif Davis (26→27), Djené (34→35), Zakaria El Ouahdi (24→25), Joe Scally (23→24), and Ludovic Blas (28→29). These are verified *source-vs-game differences*, not yet production corrections. The age audit is explicitly read-only; no player age was changed in `main`.

Important correction: the earlier unverified statement of 1,580 exact matches is superseded by the actual workflow output: 1,573 exact matches.

### Season-stat importer: failed run and root cause

GitHub Actions run `52889044115` for commit `7cd7e141a141ddff32451d305bb1e9bfa60c4e84` failed during database open with `sqlite3.DatabaseError: file is not a database`. The importer passed the compressed `.db.xz` payload directly to SQLite; it had not decompressed the XZ stream. No player statistics were written and the commit step was skipped.

The importer was corrected in commit `4b6fb19636f71ce5c8e909b7581c2e3691c8829b` to decompress the XZ file before opening it and to validate the SQLite file signature. The five release asset names were checked against the published release metadata. A successful rerun is still required before any statistics can be called imported.

### Current production status

The generated age audit and the importer correction are on `player-data-rebuild-audit`. No age, OVR, POT, market value or season statistics have been changed in production `main` as part of this work. Do not promote any of these values until source evidence and tests are reviewed.

### Follow-up validation of the statistics importer (2026-12-31)

The first decompression fix exposed a second bug in the importer: the SQLite signature check used the literal bytes for backslash + x00 rather than the actual null byte. This made a valid decompressed database fail the validation. Corrected in commit `4af2ef407522b86d36f80d775c3ad9359d11934f`; the file was re-fetched and the corrected byte literal was verified.

The first failed run after the decompression change was `52889306710` and stopped at that signature validation. A new run against commit `4af2ef...` has not yet appeared in the Actions run listing at the time of this note. The statistics importer therefore remains unverified and no statistics import is claimed.

## Source policy update: Sportsnavi as primary age source (2026-12-31)

Following direct verification of Sportsnavi's overseas-football pages, age verification for the five European leagues must use Sportsnavi first, not 11footy as the primary authority.

Verified page structures:
- League club-roster pages expose player name, date of birth, height/weight and nationality in a table.
- Individual player profiles expose date of birth and age in the form `生年月日（満年齢）`.
- Confirmed examples include Barcelona's roster, Bayern Munich's roster, Liverpool's roster, AC Milan's roster and PSG's roster. Sportsnavi's player profile examples also expose the date of birth and calculated age.

Reference pages:
- England team list: https://soccer.yahoo.co.jp/ws/category/eng/teams
- Spain team list: https://soccer.yahoo.co.jp/ws/category/esp/teams
- Germany team list: https://soccer.yahoo.co.jp/ws/category/ger/teams
- Italy team list: https://soccer.yahoo.co.jp/ws/category/ita/teams
- France team list: https://soccer.yahoo.co.jp/ws/category/fra/teams

Implementation rules:
1. For European player age, retrieve the top-division club roster DOBs from Sportsnavi and calculate age on a declared reference date. Prefer the DOB field over the displayed age so the calculation date is consistent.
2. Join records using multiple fields (club + player name, and nationality/position as corroboration); do not assume Sportsnavi's internal player ID equals the embedded 11footy `playerId`.
3. If name/club matching is ambiguous, retain the existing value as unverified and put it in a manual-review list. Never auto-assign age 24.
4. Keep 11footy as a secondary cross-check and for season statistics, not the primary age authority.
5. Preserve the source URL and retrieval date for every matched DOB. Do not overwrite OVR, POT or market values during age reconciliation.

The current 11footy age audit (1,573 matches, 7 mismatches, 1,870 unmatched) remains a valid result against that dataset only. It is not a Sportsnavi verification and must not be presented as such. The seven mismatch names and the 1,870 unmatched records require a new Sportsnavi-first reconciliation pass.


## Successful season-stat import and release freshness check (2026-12-31)

The corrected importer completed successfully in GitHub Actions run `52890214543` on commit `d59244cf2bb32899a14c2d89fa3074fad3332e2d`. The workflow committed the imported data as `2c145fbb6b5db5b71ad397417904b10562d12c89` on `player-data-rebuild-audit`.

Verified import output:
- Release resolved dynamically through GitHub's `/releases/latest` API (the importer no longer pins a hard-coded tag).
- Latest available published release at execution: `11footy-2026-11-10`, published 2026-11-11.
- 3,228 embedded European players matched by stable player ID.
- Bundesliga: 556 matched / 43 unmatched; La Liga: 701 / 24; Ligue 1: 607 / 38; Premier League: 620 / 79; Serie A: 744 / 38.
- 4,949 player-season rows were imported across the two newest seasons in the five league databases.
- The resulting `index.html` was re-fetched: 3,228 occurrences each of `seasonStats`, `statsSource`, and `statsVerified: true` were confirmed.

Important freshness limitation: dynamic release lookup prevents the importer from remaining pinned to an old tag, but it cannot create newer source data. At the time of this run, the upstream repository still exposed only the 2026-11-10 release. The weekly check will automatically use a newer release when one is actually published. It does not prove that the underlying source currently contains match data through 2026-12-31.

The importer writes only `seasonStats`, `statsSource`, and `statsVerified`. OVR, POT, marketValueEur, age, and positions remain unchanged. The workflow is on the audit branch only; production `main` and the public game site were not changed.


## Sportsnavi spot-check of age-audit exceptions (2026-12-31)

Sportsnavi roster/profile pages were checked for several of the seven 11footy-vs-game age exceptions. These are source checks only; no player ages were edited.

- Calvin Bassey: Sportsnavi Fulham player profile gives DOB 1999-12-31 and nationality Nigeria. [Profile](https://soccer.yahoo.co.jp/ws/category/eng/teams/102785/players/11835?gk=52). Sportsnavi's search-indexed age label showed 26, while the DOB-based age on the explicit audit reference date 2026-12-31 is 27. Use the DOB and a consistent reference date, not the page's cached age label.
- Max Dowman: Sportsnavi Arsenal player profile gives DOB 2009-12-31 and nationality England. [Profile](https://soccer.yahoo.co.jp/ws/category/eng/teams/4007/players/51488?gk=52). The roster also lists the same DOB. On 2026-12-31 his DOB-based age is 17; the profile's indexed age label showed 16.
- Joe Scally: Sportsnavi Borussia Mönchengladbach roster lists DOB 2002-12-31, nationality USA, position DF. [Roster](https://soccer.yahoo.co.jp/ws/category/ger/teams/4231/players?gk=56). On 2026-12-31 his DOB-based age is 24.

This spot-check confirms the DOB-based calculation rule and shows why displayed age labels can lag the declared audit date. The remaining four exceptions (Leif Davis, Djené, Zakaria El Ouahdi, Ludovic Blas) still require individual Sportsnavi DOB confirmation. No exception is auto-corrected until the source identity, club and DOB are all corroborated.
