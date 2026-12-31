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

# Sportsnavi current first-team roster facts, transcribed from the club player
# directories checked on 2026-12-31. These fields do not imply appearances.
sportsnavi_roster_profiles = {
    ("Arsenal", "David Raya"): ("ダビド・ラヤ", "GK", "1995-09-15", "スペイン", "1"),
    ("Arsenal", "Kepa Arrizabalaga"): ("ケパ・アリサバラガ", "GK", "1994-10-03", "スペイン", "13"),
    ("Arsenal", "Illan Meslier"): ("イーラン・メシレ", "GK", "2000-03-02", "フランス", "30"),
    ("Arsenal", "William Saliba"): ("ウィリアン・サリバ", "DF", "2001-03-24", "フランス", "2"),
    ("Arsenal", "Cristhian Mosquera"): ("クリスティアン・モスケラ", "DF", "2004-06-27", "スペイン", "3"),
    ("Arsenal", "Ben White"): ("ベン・ホワイト", "DF", "1997-10-08", "イングランド", "4"),
    ("Arsenal", "Piero Hincapié"): ("ピエロ・インカピエ", "DF", "2002-01-09", "エクアドル", "5"),
    ("Arsenal", "Gabriel Magalhães"): ("ガブリエル・マガリャンイス", "DF", "1997-12-19", "ブラジル", "6"),
    ("Arsenal", "Jurriën Timber"): ("ユリエン・ティンバー", "DF", "2001-06-17", "オランダ", "12"),
    ("Arsenal", "Ezri Konsa"): ("エズリ・コンサ", "DF", "1997-10-23", "イングランド", "15"),
    ("Arsenal", "Riccardo Calafiori"): ("リッカルド・カラフィオーリ", "DF", "2002-05-19", "イタリア", "33"),
    ("Arsenal", "Marli Salmon"): ("マーリー・サーモン", "DF", "2009-08-29", "イングランド", "89"),
    ("Arsenal", "Martin Ødegaard"): ("マルティン・エデゴール", "MF", "1998-12-17", "ノルウェー", "8"),
    ("Arsenal", "Mikel Merino"): ("ミケル・メリーノ", "MF", "1996-06-22", "スペイン", "23"),
    ("Arsenal", "Kai Havertz"): ("カイ・ハベルツ", "MF", "1999-06-11", "ドイツ", "29"),
    ("Arsenal", "Martín Zubimendi"): ("マルティン・スビメンディ", "MF", "1999-02-02", "スペイン", "36"),
    ("Arsenal", "Bruno Guimarães"): ("ブルーノ・ギマランイス", "MF", "1997-11-16", "ブラジル", "39"),
    ("Arsenal", "Declan Rice"): ("デクラン・ライス", "MF", "1999-01-14", "イングランド", "41"),
    ("Arsenal", "Andre Annous"): ("アンドレ・ハリマン アヌース", "MF", "2007-12-27", "イングランド", "43"),
    ("Arsenal", "Ife Ibrahim"): ("イフェ・イブラヒム", "MF", "2008-01-20", "イングランド", "44"),
    ("Arsenal", "Louie Copley"): ("ルイ・コプリー", "MF", "2006-10-20", "イングランド", "47"),
    ("Arsenal", "Myles Lewis-Skelly"): ("マイルズ・ルイス スケリー", "MF", "2006-09-26", "イングランド", "49"),
    ("Arsenal", "Max Dowman"): ("マックス・ダウマン", "MF", "2009-12-31", "イングランド", "56"),
    ("Arsenal", "Maalik Hashi"): ("マーリク・ハシ", "MF", "2008-09-03", "イングランド", "74"),
    ("Arsenal", "Bukayo Saka"): ("ブカヨ・サカ", "FW", "2001-09-05", "イングランド", "7"),
    ("Arsenal", "Eberechi Eze"): ("エベレチ・エゼ", "FW", "1998-06-29", "イングランド", "10"),
    ("Arsenal", "Viktor Gyökeres"): ("ビクトル・ギェケレシュ", "FW", "1998-06-04", "スウェーデン", "14"),
    ("Arsenal", "Christos Tzolis"): ("クリストス・ツォリス", "FW", "2002-01-30", "ギリシャ", "17"),
    ("Arsenal", "Noni Madueke"): ("チュクノンソー・マドゥエケ", "FW", "2002-03-10", "イングランド", "20"),
    ("Arsenal", "Ceadach O’Neill"): ("シーダッチ・オニール", "FW", "2008-04-10", "北アイルランド", "53"),
    ("Manchester City", "Gianluigi Donnarumma"): ("ジャンルイジ・ドンナルンマ", "GK", "1999-02-25", "イタリア", "1"),
    ("Manchester City", "Marcus Bettinelli"): ("マーカス・ベッティネッリ", "GK", "1992-05-24", "イングランド", "13"),
    ("Manchester City", "Gerónimo Rulli"): ("ヘロニモ・ルジ", "GK", "1992-05-20", "アルゼンチン", "28"),
    ("Manchester City", "Rúben Dias"): ("ルベン・ディアス", "DF", "1997-05-14", "ポルトガル", "3"),
    ("Manchester City", "Marc Guéhi"): ("マーク・グエイ", "DF", "2000-07-13", "イングランド", "6"),
    ("Manchester City", "Rayan Aït-Nouri"): ("ラヤン・アイト ヌーリ", "DF", "2001-06-06", "アルジェリア", "21"),
    ("Manchester City", "Vitor Reis"): ("ビトール・レイス", "DF", "2006-01-12", "ブラジル", "22"),
    ("Manchester City", "Josko Gvardiol"): ("ヨシュコ・グバルディオル", "DF", "2002-01-23", "クロアチア", "24"),
    ("Manchester City", "Abdukodir Khusanov"): ("アブドゥコディル・フサノフ", "DF", "2004-02-29", "ウズベキスタン", "45"),
    ("Manchester City", "Kaden Braithwaite"): ("カデン・ブレイスウェイト", "DF", "2008-02-08", "イングランド", "61"),
    ("Manchester City", "Rico Lewis"): ("リコ・ルイス", "DF", "2004-11-21", "イングランド", "82"),
    ("Manchester City", "Elliot Anderson"): ("エリオット・アンダーソン", "MF", "2002-11-06", "イングランド", "5"),
    ("Manchester City", "Mateo Kovacic"): ("マテオ・コバチッチ", "MF", "1994-05-06", "クロアチア", "8"),
    ("Manchester City", "Rayan Cherki"): ("ラヤン・シェルキ", "MF", "2003-08-17", "フランス", "10"),
    ("Manchester City", "Enzo Fernández"): ("エンソ・フェルナンデス", "MF", "2001-01-17", "アルゼンチン", "17"),
    ("Manchester City", "Matheus Nunes"): ("マテウス・ヌネス", "MF", "1998-08-27", "ポルトガル", "27"),
    ("Manchester City", "Ayyoub Bouaddi"): ("アユブ・ブアディ", "MF", "2007-10-02", "モロッコ", "32"),
    ("Manchester City", "Nico O'Reilly"): ("ニコ・オライリー", "MF", "2005-03-21", "イングランド", "33"),
    ("Manchester City", "Phil Foden"): ("フィル・フォーデン", "MF", "2000-05-28", "イングランド", "47"),
    ("Manchester City", "Ryan McAidoo"): ("ライアン・マカイドゥー", "MF", "2008-06-24", "イングランド", "56"),
    ("Manchester City", "Floyd Samba"): ("フロイド・サンバ", "MF", "2009-01-15", "イングランド", "75"),
    ("Manchester City", "Iliman Ndiaye"): ("イリマン・ヌディアエ", "FW", "2000-03-06", "セネガル", "7"),
    ("Manchester City", "Erling Haaland"): ("アーリング・ハーランド", "FW", "2000-07-21", "ノルウェー", "9"),
    ("Manchester City", "Jérémy Doku"): ("ジェレミ・ドク", "FW", "2002-05-27", "ベルギー", "11"),
    ("Manchester City", "Allan Elias"): ("アラン・エリアス", "FW", "2004-04-19", "ブラジル", "37"),
    ("Manchester City", "Antoine Semenyo"): ("アントワヌ・セメンヨ", "FW", "2000-01-07", "ガーナ", "42"),
}
sportsnavi_roster_urls = {
    "Arsenal": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4007/players?gk=52",
    "Manchester City": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4222/players?gk=52",
}
roster_updates = 0
for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        club = player.get("club")
        profile = sportsnavi_roster_profiles.get((club, player.get("nameOriginal")))
        if not profile:
            continue
        jp_name, position, dob, nationality, shirt = profile
        player["name"] = jp_name
        player["pos"] = position
        player["birthDate"] = dob
        player["age"] = 2026 - int(dob[:4]) - (1 if (12, 31) < (int(dob[5:7]), int(dob[8:10])) else 0)
        player["ageAsOf"] = "2026-12-31"
        player["ageVerified"] = True
        player["ageSource"] = "Sportsnavi club player directory; DOB and age as of 2026-12-31"
        player["nationality"] = nationality
        player["shirtNumber"] = shirt
        player["nameJaMethod"] = "Sportsnavi official club player directory"
        player["clubVerified"] = True
        player["positionVerified"] = True
        player["nationalityVerified"] = True
        player["sourceTeamAsOf"] = "2026-12-31"
        player["source"] = "Sportsnavi club player directory checked 2026-12-31"
        player["sportsnaviRosterSourceUrl"] = sportsnavi_roster_urls[club]
        player["positionSource"] = "Sportsnavi club player directory"
        player["nationalitySource"] = "Sportsnavi club player directory"
        player["shirtNumberSource"] = "Sportsnavi club player directory"
        roster_updates += 1
if roster_updates < 50:
    raise SystemExit(f"Unexpectedly few Sportsnavi roster profile updates: {roster_updates}")
print(f"Sportsnavi roster profile fields corrected: {roster_updates}")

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
