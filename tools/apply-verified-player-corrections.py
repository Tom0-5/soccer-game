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
matches = [p for p in data["players"] if p.get("playerId") == "6730" or p.get("nameOriginal") == "Bruno Fernandes"]
if len(matches) != 1:
    raise SystemExit(f"Expected exactly one Bruno Fernandes record, found {len(matches)}")
p = matches[0]
p.update({
    "name": "ブルーノ・フェルナンデス",
    "age": 32,
    "shirtNumber": "8",
    "nationality": "ポルトガル",
    "nameJaMethod": "Sportsnavi official roster",
    "birthDate": "1994-09-08",
    "ageAsOf": "2026-12-31",
    "ageSource": "Sportsnavi: https://soccer.yahoo.co.jp/ws/category/eng/teams/4080/players/4898",
    "ageVerified": True,
    "positionRegistrationStatus": "registered-category-fallback",
    "positionSource": "Sportsnavi Manchester United roster: MF; https://soccer.yahoo.co.jp/ws/category/eng/teams/4080/directory",
    "positionVerified": True,
    "sourceTeamAsOf": "2026-12-31",
    "source": "Sportsnavi Manchester United roster/profile; verified 2026-12-31"
})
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
print("Corrected Bruno Fernandes: age=32, DOB=1994-09-08, nationality=Portugal, shirt=8, position=MF.")
print("Added market player-name layout rule.")
print(f"Player records: {len(data['players'])}")


# Sportsnavi-verified Manchester City roster corrections (2026-12-31).
# Keep this list restricted to names actually shown on the Sportsnavi roster page.
roster = [
    ("Gianluigi Donnarumma","ジャンルイジ・ドンナルンマ","GK","1999-02-25","イタリア","1"),
    ("Marcus Bettinelli","マーカス・ベッティネッリ","GK","1992-05-24","イングランド","13"),
    ("Gerónimo Rulli","ヘロニモ・ルジ","GK","1992-05-20","アルゼンチン","28"),
    ("Rúben Dias","ルベン・ディアス","DF","1997-05-14","ポルトガル","3"),
    ("Marc Guéhi","マーク・グエイ","DF","2000-07-13","イングランド","6"),
    ("Rayan Aït-Nouri","ラヤン・アイト ヌーリ","DF","2001-06-06","アルジェリア","21"),
    ("Vitor Reis","ビトール・レイス","DF","2006-01-12","ブラジル","22"),
    ("Josko Gvardiol","ヨシュコ・グバルディオル","DF","2002-01-23","クロアチア","24"),
    ("Abdukodir Khusanov","アブドゥコディル・フサノフ","DF","2004-02-29","ウズベキスタン","45"),
    ("Kaden Braithwaite","カデン・ブレイスウェイト","DF","2008-02-08","イングランド","61"),
    ("Rico Lewis","リコ・ルイス","DF","2004-11-21","イングランド","82"),
    ("Elliot Anderson","エリオット・アンダーソン","MF","2002-11-06","イングランド","5"),
    ("Mateo Kovacic","マテオ・コバチッチ","MF","1994-05-06","クロアチア","8"),
    ("Rayan Cherki","ラヤン・シェルキ","MF","2003-08-17","フランス","10"),
    ("Enzo Fernández","エンソ・フェルナンデス","MF","2001-01-17","アルゼンチン","17"),
    ("Matheus Nunes","マテウス・ヌネス","MF","1998-08-27","ポルトガル","27"),
    ("Ayyoub Bouaddi","アユブ・ブアディ","MF","2007-10-02","モロッコ","32"),
    ("Nico O'Reilly","ニコ・オライリー","MF","2005-03-21","イングランド","33"),
    ("Phil Foden","フィル・フォーデン","MF","2000-05-28","イングランド","47"),
    ("Ryan McAidoo","ライアン・マカイドゥー","MF","2008-06-24","イングランド","56"),
    ("Floyd Samba","フロイド・サンバ","MF","2009-01-15","ドイツ","75"),
    ("Iliman Ndiaye","イリマン・ヌディアエ","FW","2000-03-06","セネガル","7"),
    ("Erling Haaland","アーリング・ハーランド","FW","2000-07-21","ノルウェー","9"),
    ("Jérémy Doku","ジェレミ・ドク","FW","2002-05-27","ベルギー","11"),
    ("Allan Elias","アラン・エリアス","FW","2004-04-19","ブラジル","37"),
    ("Antoine Semenyo","アントワヌ・セメンヨ","FW","2000-01-07","ガーナ","42"),
]
verified_at = "2026-12-31"
source_url = "https://soccer.yahoo.co.jp/ws/category/eng/teams/4222/players?gk=52"
updated_roster = []
unmatched_roster = []
for original, display_name, position, dob, nationality, shirt in roster:
    matches = [
        p for p in data["players"]
        if p.get("league") == "Premier League"
        and p.get("club") == "Manchester City"
        and p.get("nameOriginal") == original
    ]
    if len(matches) != 1:
        unmatched_roster.append({"nameOriginal": original, "matches": len(matches)})
        continue
    player = matches[0]
    year, month, day = map(int, dob.split("-"))
    age = 2026 - year - (1 if (12, 31) < (month, day) else 0)
    player.update({
        "name": display_name,
        "nameJaMethod": "Sportsnavi roster verified",
        "pos": position,
        "age": age,
        "birthDate": dob,
        "ageAsOf": verified_at,
        "ageSource": "Sportsnavi Manchester City roster; date of birth",
        "ageVerified": True,
        "nationality": nationality,
        "shirtNumber": shirt,
        "positionSource": "Sportsnavi Manchester City roster; registered position",
        "positionVerified": True,
        "sourceTeamAsOf": verified_at,
        "source": "Sportsnavi Manchester City roster, verified 2026-12-31",
        "sportsnaviRosterSourceUrl": source_url,
    })
    updated_roster.append(original)

html = path.read_text(encoding="utf-8")
start = html.index(marker) + len(marker)
depth = 0
in_string = False
escaped = False
end = None
for i in range(start, len(html)):
    ch = html[i]
    if in_string:
        if escaped: escaped = False
        elif ch == "\\\\": escaped = True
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
    raise SystemExit("Could not locate market JSON after Sportsnavi roster corrections")
html = html[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + html[end:]
path.write_text(html, encoding="utf-8")
print(f"Sportsnavi Manchester City roster corrections: {len(updated_roster)} updated; {len(unmatched_roster)} not matched.")
if unmatched_roster:
    print("Unmatched Sportsnavi roster entries:", json.dumps(unmatched_roster, ensure_ascii=False))


# Sportsnavi-verified Arsenal players with recorded 2026-27 appearances.
# Players are included here only where Sportsnavi's current-season stats/profile show appearances.
arsenal_roster = [
    ("Martin Ødegaard","マルティン・エデゴール","MF","1998-12-17","ノルウェー","8"),
    ("Mikel Merino","ミケル・メリーノ","MF","1996-06-22","スペイン","23"),
    ("Gabriel Magalhães","ガブリエル・マガリャンイス","DF","1997-12-19","ブラジル","6"),
    ("Declan Rice","デクラン・ライス","MF","1999-01-14","イングランド","41"),
    ("Kai Havertz","カイ・ハベルツ","MF","1999-06-11","ドイツ","29"),
    ("Bukayo Saka","ブカヨ・サカ","FW","2001-09-05","イングランド","7"),
    ("Christos Tzolis","クリストス・ツォリス","FW","2002-01-30","ギリシャ","17"),
    ("Bruno Guimarães","ブルーノ・ギマランイス","MF","1997-11-16","ブラジル","39"),
    ("Viktor Gyökeres","ビクトル・ギェケレシュ","FW","1998-06-04","スウェーデン","14"),
]
updated_arsenal = []
unmatched_arsenal = []
for original, display_name, position, dob, nationality, shirt in arsenal_roster:
    matches = [
        p for p in data["players"]
        if p.get("league") == "Premier League"
        and p.get("club") == "Arsenal"
        and p.get("nameOriginal") == original
    ]
    if len(matches) != 1:
        unmatched_arsenal.append({"nameOriginal": original, "matches": len(matches)})
        continue
    player = matches[0]
    year, month, day = map(int, dob.split("-"))
    age = 2026 - year - (1 if (12, 31) < (month, day) else 0)
    player.update({
        "name": display_name,
        "nameJaMethod": "Sportsnavi roster verified",
        "pos": position,
        "age": age,
        "birthDate": dob,
        "ageAsOf": verified_at,
        "ageSource": "Sportsnavi Arsenal player profile; date of birth",
        "ageVerified": True,
        "nationality": nationality,
        "shirtNumber": shirt,
        "positionSource": "Sportsnavi Arsenal player roster; registered position",
        "positionVerified": True,
        "sourceTeamAsOf": verified_at,
        "source": "Sportsnavi Arsenal roster and 2026-27 appearance records, verified 2026-12-31",
        "sportsnaviRosterSourceUrl": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4007/players?gk=52",
    })
    updated_arsenal.append(original)

html = path.read_text(encoding="utf-8")
start = html.index(marker) + len(marker)
depth = 0
in_string = False
escaped = False
end = None
for i in range(start, len(html)):
    ch = html[i]
    if in_string:
        if escaped: escaped = False
        elif ch == "\\\\": escaped = True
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
    raise SystemExit("Could not locate market JSON after Arsenal corrections")
html = html[:start] + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + html[end:]
path.write_text(html, encoding="utf-8")
print(f"Sportsnavi Arsenal appearance-backed corrections: {len(updated_arsenal)} updated; {len(unmatched_arsenal)} not matched.")
if unmatched_arsenal:
    print("Unmatched Arsenal entries:", json.dumps(unmatched_arsenal, ensure_ascii=False))
