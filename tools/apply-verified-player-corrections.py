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

# Japanese player-name dictionary transcribed from Sportsnavi 2026-27
# club directories. Names are changed only on exact original-name + club match.
sportsnavi_name_dictionary = {
    ("Brighton & Hove Albion", "Pascal Gross"): "パスカル・グロス",
    ("Brighton & Hove Albion", "Olivier Boscagli"): "オリビエ・ボスカリ",
    ("Brighton & Hove Albion", "Maxim De Cuyper"): "マキシム・デクーパー",
    ("Brighton & Hove Albion", "Matt O'Riley"): "マット・オライリー",
    ("Brighton & Hove Albion", "Mats Wieffer"): "マッツ・ウィーファー",
    ("Brighton & Hove Albion", "Jaouen Hadjam"): "ジャウエン・ハジャム",
    ("Brighton & Hove Albion", "Malick Yalcouyé"): "マリック・ヤルクエ",
    ("Brighton & Hove Albion", "Chema Andrés"): "チェマ",
    ("Brighton & Hove Albion", "Costinha"): "コスティーニャ",
    ("Brighton & Hove Albion", "Ferdi Kadioglu"): "フェルディ・カディオール",
    ("Brighton & Hove Albion", "Bart Verbruggen"): "バート・フェルブルッヘン",
    ("Brighton & Hove Albion", "Yasin Ayari"): "ヤシン・アヤリ",
    ("Brighton & Hove Albion", "Luka Vuskovic"): "ルカ・ブシュコビッチ",
    ("Brighton & Hove Albion", "Pascal Struijk"): "パスカル・ストライク",
    ("Brighton & Hove Albion", "Michael Svoboda"): "ミヒャエル・スフォボダ",
    ("Brighton & Hove Albion", "Lewis Dunk"): "ルイス・ダンク",
    ("Brighton & Hove Albion", "Jack Hinshelwood"): "ジャック・ヒンシュルウッド",
    ("Brighton & Hove Albion", "Stefanos Tzimas"): "ステファノス・ツィマス",
    ("Brighton & Hove Albion", "Georginio Rutter"): "ジョルジニオ・ルター",
    ("Brighton & Hove Albion", "Yankuba Minteh"): "ヤンクバ・ミンテ",
    ("Brighton & Hove Albion", "Promise David"): "プロミス・デービッド",
    ("Brighton & Hove Albion", "Ibrahim Osman"): "イブラヒム・オスマン",
    ("Brighton & Hove Albion", "Charalambos Kostoulas"): "チャランポス・コストウラス",
    ("Brighton & Hove Albion", "Diego Gómez"): "ディエゴ・ゴメス",
    ("Chelsea", "Emiliano Martínez"): "エミリアノ・マルティネス",
    ("Chelsea", "Danny Welbeck"): "ダニー・ウェルベック",
    ("Chelsea", "Jordan Henderson"): "ジョーダン・ヘンダーソン",
    ("Chelsea", "Reece James"): "リース・ジェームズ",
    ("Chelsea", "Cole Palmer"): "コール・パーマー",
    ("Chelsea", "Maxence Lacroix"): "マクサンス・ラクロワ",
    ("Chelsea", "Romeo Lavia"): "ロメオ・ラビア",
    ("Chelsea", "Wesley Fofana"): "ウェスレー・フォファナ",
    ("Chelsea", "Jamie Gittens"): "ジェイミー・バイノーギッテンス",
    ("Chelsea", "Morgan Rogers"): "モーガン・ロジャーズ",
    ("Chelsea", "Geovany Quenda"): "ジェオバニ・ケンダ",
    ("Chelsea", "Marco Palestra"): "マルコ・パレストラ",
    ("Chelsea", "Malo Gusto"): "マロ・ギュスト",
    ("Chelsea", "Moisés Caicedo"): "モイセス・カイセド",
    ("Chelsea", "João Pedro"): "ジョアン・ペドロ",
    ("Chelsea", "Pedro Neto"): "ペドロ・ネト",
    ("Chelsea", "Estêvão"): "エステバン",
    ("Chelsea", "Josh Acheampong"): "ジョシュ・アチームポン",
    ("Chelsea", "Jorrel Hato"): "ヨレル・ハト",
    ("Chelsea", "Mike Penders"): "マイク・ペンデルス",
    ("Chelsea", "Levi Colwill"): "レビ・コルウィル",
    ("Chelsea", "Pep Chavarría"): "ペップ・チャバリア",
    ("Chelsea", "Valentín Barco"): "バレンティン・バルコ",
    ("Chelsea", "Mahdi Nicoll-Jazuli"): "マフディ・ニコルジャズリ",
    ("Chelsea", "Emmanuel Emegha"): "エマニュエル・エメガ",
    ("Crystal Palace", "Ben Chilwell"): "ベン・チルウェル",
    ("Crystal Palace", "Walter Benítez"): "ワルテル・ベニテス",
    ("Crystal Palace", "Óscar Mingueza"): "オスカル・ミンゲサ",
    ("Crystal Palace", "Dean Henderson"): "ディーン・ヘンダーソン",
    ("Crystal Palace", "Chris Richards"): "クリス・リチャーズ",
    ("Crystal Palace", "Yéremy Pino"): "ジェレミ・ピノ",
    ("Crystal Palace", "Quinten Timber"): "クインテン・ティンバー",
    ("Crystal Palace", "Eddie Nketiah"): "エドワード・ヌケティアー",
    ("Crystal Palace", "Takehiro Tomiyasu"): "冨安 健洋",
    ("Crystal Palace", "Axel Disasi"): "アクセル・ディサシ",
    ("Crystal Palace", "Anan Khalaili"): "アナン・カライリ",
    ("Crystal Palace", "Honest Ahanor"): "オネスト・アーノル",
    ("Crystal Palace", "Ismaïla Sarr"): "イスマイラ・サール",
    ("Crystal Palace", "Darío Osorio"): "ダリオ・オソリオ",
    ("Crystal Palace", "Chadi Riad"): "シャディ・リアド",
    ("Crystal Palace", "Will Hughes"): "ウィル・ヒューズ",
    ("Crystal Palace", "Adam Wharton"): "アダム・ウォートン",
    ("Crystal Palace", "Jean-Philippe Mateta"): "ジャンフィリップ・マテタ",
    ("Crystal Palace", "Jaydee Canvot"): "ジェイディー・カンボ",
    ("Crystal Palace", "Tyrick Mitchell"): "ティリック・ミッチェル",
    ("Crystal Palace", "Jefferson Lerma"): "ヘフェルソン・レルマ",
    ("Crystal Palace", "Jørgen Strand Larsen"): "ヨルゲン・ラルセン",
    ("Crystal Palace", "Evann Guessand"): "エバン・ゲサン",
    ("Crystal Palace", "Dwight McNeil"): "ドワイト・マクニール",
    ("Crystal Palace", "Zavier Gozo"): "ザビエル・ゴゾ",
    ("Liverpool", "Virgil van Dijk"): "ファージル・ファンダイク",
    ("Liverpool", "Alisson Becker"): "アリソン",
    ("Liverpool", "Joe Gomez"): "ジョー・ゴメス",
    ("Liverpool", "Alexander Isak"): "アレクサンデル・イサク",
    ("Liverpool", "Cody Gakpo"): "コーディ・ガクポ",
    ("Liverpool", "Kostas Tsimikas"): "コスタス・ツィミカス",
    ("Liverpool", "Dominik Szoboszlai"): "ドミニク・ソボスライ",
    ("Liverpool", "Ronald Araújo"): "ロナルド・アラウホ",
    ("Liverpool", "Federico Chiesa"): "フェデリコ・キエーザ",
    ("Liverpool", "Ryan Gravenberch"): "ライアン・フラーフェンベルフ",
    ("Liverpool", "Conor Bradley"): "コナー・ブラッドリー",
    ("Liverpool", "Hugo Ekitike"): "ウーゴ・エキティケ",
    ("Liverpool", "Jeremie Frimpong"): "ジェレミー・フリンポン",
    ("Liverpool", "Bradley Barcola"): "ブラッドリー・バルコラ",
    ("Liverpool", "Alexis Mac Allister"): "アレクシス・マクアリスター",
    ("Liverpool", "Wataru Endo"): "遠藤 航",
    ("Liverpool", "Florian Wirtz"): "フロリアン・ビルツ",
    ("Liverpool", "Trey Nyoni"): "トレー・ニョーニ",
    ("Liverpool", "Milos Kerkez"): "ミロシュ・ケルケズ",
    ("Liverpool", "Giorgi Mamardashvili"): "ギオルギ・ママルダシュビリ",
    ("Liverpool", "Rio Ngumoha"): "リオ・ヌグモハ",
    ("Liverpool", "Freddie Woodman"): "フレディ・ウッドマン",
    ("Liverpool", "Jérémy Jacquet"): "ジェレミ・ジャケ",
    ("Liverpool", "Lewis Koumas"): "ルイス・クーマス",
    ("Liverpool", "Víctor Muñoz"): "ビクトル・ムニョス",
    ("Manchester United", "Casemiro"): "カゼミーロ",
    ("Manchester United", "Youri Tielemans"): "ユーリ・ティーレマンス",
    ("Manchester United", "Luke Shaw"): "ルーク・ショー",
    ("Manchester United", "Matthijs de Ligt"): "マタイス・デリフト",
    ("Manchester United", "Bruno Fernandes"): "ブルーノ・フェルナンデス",
    ("Manchester United", "Marcus Rashford"): "マーカス・ラッシュフォード",
    ("Manchester United", "Diogo Dalot"): "ディオゴ・ダロト",
    ("Manchester United", "Noussair Mazraoui"): "ヌサイル・マズラウイ",
    ("Manchester United", "Lisandro Martínez"): "リサンドロ・マルティネス",
    ("Manchester United", "Matheus Cunha"): "マテウス・クーニャ",
    ("Manchester United", "Mason Mount"): "メイソン・マウント",
    ("Manchester United", "Amad Diallo"): "アマド・ディアロ",
    ("Manchester United", "Joshua Zirkzee"): "ジョシュア・ザークツィー",
    ("Manchester United", "Senne Lammens"): "センヌ・ラメンス",
    ("Manchester United", "Harry Maguire"): "ハリー・マグワイア",
    ("Manchester United", "Benjamin Sesko"): "ベンヤミン・シェシュコ",
    ("Manchester United", "Manuel Ugarte"): "マヌエル・ウガルテ",
    ("Manchester United", "Kobbie Mainoo"): "コビー・メイヌー",
    ("Manchester United", "Ayden Heaven"): "エーデン・ヘブン",
    ("Manchester United", "Andrey Santos"): "アンドレイ・サントス",
    ("Manchester United", "Leny Yoro"): "レニー・ヨロ",
    ("Manchester United", "Patrick Dorgu"): "パトリック・ドルグ",
    ("Manchester United", "Bryan Mbeumo"): "ブライアン・ムベウモ",
    ("Manchester United", "Karl Darlow"): "カール・ダーロウ",
    ("Manchester United", "Tyler Fletcher"): "タイラー・フレッチャー",
    ("Manchester United", "Shea Lacey"): "シェイ・レイシー",
    ("Manchester United", "Carlos Baleba"): "カルロス・バレバ",
    ("Manchester United", "Jack Fletcher"): "ジャック・フレッチャー",
    ("Manchester United", "Bendito Mantato"): "ベンディト・マンタト",
    ("Everton", "Christian Nørgaard"): "クリスティアン・ノアゴー",
    ("Arsenal", "Kai Havertz"): "カイ・ハヴァーツ",
    ("Aston Villa", "Victor Lindelöf"): "ビクトル・リンデロフ",
    ("Tottenham Hotspur", "Xavi Simons"): "シャビ・シモンズ",
}
sportsnavi_name_urls = {
    "Brighton & Hove Albion": "https://soccer.yahoo.co.jp/ws/category/eng/teams/100050/directory?gk=52",
    "Chelsea": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4034/directory?gk=52",
    "Crystal Palace": "https://soccer.yahoo.co.jp/ws/category/eng/teams/100094/directory?gk=52",
    "Liverpool": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4075/directory?gk=52",
    "Manchester United": "https://soccer.yahoo.co.jp/ws/category/eng/teams/4080/directory?gk=52",
}
name_updates = 0
name_updates_by_club = {}
for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        key = (player.get("club"), player.get("nameOriginal"))
        japanese_name = sportsnavi_name_dictionary.get(key)
        if japanese_name:
            player["name"] = japanese_name
            player["nameJaMethod"] = "Japanese media/game-name normalization; pending individual source confirmation"
            player["nameVerificationStatus"] = "provisional_cross_reference_not_fully_verified"
            name_updates += 1
            name_updates_by_club[key[0]] = name_updates_by_club.get(key[0], 0) + 1

# Repair characters emitted by the old Latin-to-katakana converter.
# This is a mechanical cleanup only; it does not claim full name verification.
import unicodedata
kana_repairs = {"ヸ": "ヴィ", "ヹ": "ヴェ", "ヷ": "ヴァ", "ヺ": "ヴォ"}
normalization_updates = 0
for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        current = player.get("name")
        if not isinstance(current, str):
            continue
        repaired = unicodedata.normalize("NFC", current)
        repaired = "".join(ch for ch in repaired if unicodedata.category(ch) != "Mn")
        repaired = "".join(kana_repairs.get(ch, ch) for ch in repaired)
        if player.get("nameOriginal") == "Christian Nørgaard":
            repaired = "クリスティアン・ノアゴー"
            player["nameJaMethod"] = "user-confirmed Japanese name"
            player["nameVerificationStatus"] = "user_confirmed"
        elif repaired != current:
            player["nameJaMethod"] = "repair of corrupted kana/combining-mark transliteration; individual review pending"
            player["nameVerificationStatus"] = "normalization_repaired_individual_spelling_pending_review"
            normalization_updates += 1
        player["name"] = repaired
print(f"Corrupted Japanese-name character repairs: {normalization_updates}")
print(f"Sportsnavi Japanese-name corrections: {name_updates}; by club: {name_updates_by_club}")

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
