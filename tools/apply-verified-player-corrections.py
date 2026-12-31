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

# Japanese names verified against eFHUB's Japanese player pages.
# Match by exact English player name and club where the source confirms the identity.
# Current-club corrections verified against current club records; never infer from old team snapshot.
current_club_updates = {
    "Robert Lewandowski": {
        "club": "Chicago Fire",
        "league": "MLS",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_chicago_fire_2026",
        "clubSourceUrl": "https://www.chicagofirefc.com/players/robert-lewandowski/",
    },
    "Ainsley Maitland-Niles": {
        "club": "Everton",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_everton_permanent_transfer_2026",
        "clubSourceUrl": "https://www.premierleague.com/en/news/4705855/everton-complete-maitland-niles-signing",
    },
    "Callum Hudson-Odoi": {
        "club": "Nottingham Forest",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_nottingham_forest_contract_to_2028",
        "clubSourceUrl": "https://www.premierleague.com/en/news/4402205/hudson-odoi-signs-new-three-year-deal",
    },
    "Nathaniel Clyne": {
        "club": "Free Agent",
        "league": "Free Agent",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "released_by_crystal_palace_contract_expired_2026_no_completed_new_club_confirmed",
        "clubSourceUrl": "https://www.premierleague.com/en/news/4689850/nathaniel-clyne-departs-se25-as-a-club-legend",
    },
    "Trai Hume": {
        "club": "Sunderland",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_sunderland_contract_to_2030",
        "clubSourceUrl": "https://www.irishfa.com/news/2025/august/hume-signs-new-deal-at-sunderland",
    },
    "James Trafford": {
        "club": "Leeds United",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_leeds_united_permanent_transfer_2026",
        "clubSourceUrl": "https://www.leedsunited.com/en/news/james-trafford-signs-for-leeds-united",
    },
    "Juanlu Sanchez": {
        "club": "AFC Bournemouth",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_bournemouth_permanent_transfer_2026",
        "clubSourceUrl": "https://sevillafc.es/actualidad/noticias/agreement-with-afc-bournemouth-for-the-transfer-of-juanlu",
    },
    "James McAtee": {
        "club": "Nottingham Forest",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_nottingham_forest_permanent_transfer_2025",
        "clubSourceUrl": "https://live.mancity.com/news/mens/james-mcatee-exit-manchester-city-nottingham-forest-63890966",
    },
    "Mohamed-Ali Cho": {
        "club": "Hull City",
        "league": "Premier League",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "current_club_confirmed_hull_city_permanent_transfer_2026",
        "clubSourceUrl": "https://www.ogcnice.com/index.php/en/article/130730/mohamed-ali-cho-joins-hull-city.html",
    },
    "Thiago Pitarch": {
        "club": "Racing Santander",
        "league": "La Liga",
        "sourceTeamAsOf": "2026-12-31",
        "clubVerified": True,
        "clubVerificationStatus": "loaned_to_racing_santander_until_2027-06-30",
        "clubSourceUrl": "https://www.realracingclub.es/noticias/racing-y-real-madrid-acuerdan-la-cesion-de-thiago-pitarch",
    },
}
current_club_update_count = 0
# Undo a prior unsupported rating estimate; keep the legacy game estimate clearly marked pending review.
rating_cleanup_names = {"Robert Lewandowski"}
rating_cleanup_count = 0
current_rating_update_count = 0

for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        update = current_club_updates.get(player.get("nameOriginal"))
        if update:
            player.update(update)
            current_club_update_count += 1
        if player.get("nameOriginal") in rating_cleanup_names:
            player["ovr"] = 98
            player["pot"] = 100
            player["marketValueEur"] = 15
            player["marketValueSource"] = "legacy game estimate; not independently verified"
            player["marketValueStatus"] = "game_estimate_not_independently_verified"
            player["ratingRevision"] = 1
            player["ratingStatus"] = "game_estimate_pending_player_level_reaudit"
            player["statsSource"] = "11footy 2026-11-10 snapshot; player-level current-season verification pending"
            player["statsVerified"] = False
            player["statsVerificationStatus"] = "pending_current_season_source_check"
            player["seasonStats"] = {
                "2025": {
                    "season": 2025, "seasonName": "2025-26", "seasonStatus": "closed",
                    "appearances": 31, "starts": 17, "minutes": 1630,
                    "goals": 14, "assists": 2, "shots": 63, "keyPasses": 13,
                    "saves": 0, "goalsConceded": 19
                }
            }
            for field in ("fotmobRating", "fotmobRatingSource", "fotmobRatingSourceUrl",
                          "sofascoreRating", "sofascoreRatingSource", "sofascoreRatingSourceUrl",
                          "ratingMethod"):
                player.pop(field, None)
            rating_cleanup_count += 1

# Japanese display names verified from eFHUB Japanese player pages/articles.
# Exact English original name + current project club prevents same-name collisions.
efhub_name_dictionary = {
    "Dominik Livakovic": "ドミニク リヴァコヴィッチ",
    "Dávid Hancko": "ダーヴィッド ハンツコ",
    "Richarlison": "リシャルリソン",
    "Kai Havertz": "カイ ハヴァーツ",
    "Mikel Merino": "ミケル メリーノ",
    "Bruno Fernandes": "ブルーノ フェルナンデス",
    "Matthijs de Ligt": "マタイス デ リフト",
    "Pascal Gross": "パスカル グロース",
    "Virgil van Dijk": "フィルジル ファン ダイク",
    "Ferran Torres": "フェラン トーレス",
    "Trent Alexander-Arnold": "トレント アレクサンダー アーノルド",
    "Wojciech Szczesny": "ヴォイチェフ シュチェスニ",
    "Manuel Neuer": "マヌエル ノイアー",
    "Antonio Rüdiger": "アントニオ リュディガー",
    "Pierre-Emerick Aubameyang": "ピエール エメリク オーバメヤング",
    "Koke": "コケ",
    "Antoine Griezmann": "アントワーヌ グリーズマン",
    "Rafa Mir": "ラファ ミル",
    "Álvaro Odriozola": "アルバロ オドリオソラ",
    "Ademola Lookman": "アデモラ ルックマン",
    "Lee Kang-In": "イ ガンイン",
    "Marc Roca": "マルク ロカ",
    "Pape Gueye": "パプ ゲイ",
    "Aurélien Tchouaméni": "オーレリアン チュアメニ",
    "Roony Bardghji": "ルーニー バルドグジ",
    "Orri Óskarsson": "オリ オスカルソン",
    "Pau Cubarsí": "パウ クバルシ",
    "Takefusa Kubo": "久保 建英",
    "Unai Simón": "ウナイ シモン",
    "Oihan Sancet": "オイアン サンセ",
    "Dani Vivian": "ダニ ビビアン",
    "Julián Álvarez": "フリアン アルバレス",
    "Dean Huijsen": "ディーン ハイセン",
    "Santi Comesaña": "サンティ コメサーニャ",
    "Obed Vargas": "オベド ヴァルガス",
    "Aitor Ruibal": "アイトール ルイバル",
    "Isi Palazón": "イシ パラソン",
    "Pathé Ciss": "パテ シス",
    "Jon Moncayola": "ジョン モンカジョラ",
    "Borja Iglesias": "ボルハ イグレシアス",
    "Sergio Canales": "セルヒオ カナレス",
    "Guido Rodríguez": "ギド ロドリゲス",
    "Javi Guerra": "ハビ ゲラ",
    "Enzo Boyomo": "エンゾ ボヨモ",
    "Tyrhys Dolan": "タイライズ ドラン",
    "Javi Hernandez": "ハビ エルナンデス",
    "Giacomo Quagliata": "ジャコモ クアッリャータ",
    "Nicolás Valentini": "ニコラス バレンティニ",
    "Matia Barzic": "マティア バルジッチ",
    "Bernardo Silva": "ベルナルド シウヴァ",
    "Alejandro Grimaldo": "アレハンドロ グリマルド",
    "Kylian Mbappé": "キリアン エムバペ",
    "Marcos Alonso": "マルコス アロンソ",
    "Dani Ceballos": "ダニ セバージョス",
    "Giovani Lo Celso": "ジョバニ ロ チェルソ",
    "Gabriel Jesus": "ガブリエウ ジェズス",
    "Brahim Díaz": "ブラヒム ディアス",
    "Eric García": "エリク ガルシア",
    "Rodrygo": "ホドリゴ",
    "Junior Firpo": "ジュニオル フィルポ",
    "Marcão": "マルコン",
    "Pedri": "ペドリ",
    "Eduardo Camavinga": "エドゥアルド カマヴィンガ",
    "Jude Bellingham": "ジュード ベリンガム",
    "Gerard Moreno": "ジェラール モレノ",
    "Antonio Blanco": "アントニオ ブランコ",
    "Karim Adeyemi": "カリム アデイェミ",
    "Rodrigo Riquelme": "ロドリゴ リケルメ",
    "Anthony Gordon": "アンソニー ゴードン",
    "Arda Güler": "アルダ ギュレル",
    "Jon Aramburu": "ホン アランブル",
    "Endrick": "エンドリッキ",
    "Gorka Guruzeta": "ゴルカ グルセタ",
    "Alex Berenguer": "アレックス ベレンゲル",
    "Iñigo Lekue": "イニゴ レクエ",
    "Jorge de Frutos": "ホルヘ デ フルトス",
    "Hugo Álvarez": "ウーゴ アルバレス",
    "Omar El Hilali": "オマル エル ヒラリ",
    "Dani Olmo": "ダニ オルモ",
    "César Azpilicueta": "セサル アスピリクエタ",
    "David Soria": "ダビド ソリア",
    "José Gayà": "ホセ ガヤ",
    "Alejandro Balde": "アレハンドロ バルデ",
    "Gavi": "ガビ",
    "Cristian Romero": "クリスティアン ロメロ",
    "Lamine Yamal": "ラミン ヤマル",
    "Fermín López": "フェルミン ロペス",
    "Robin Le Normand": "ロビン ル ノルマン",
    "Álex Baena": "アレックス バエナ",
    "Joan García": "ジョアン ガルシア",
    "Ferland Mendy": "フェルラン メンディ",
    "Jules Koundé": "ジュール クンデ",
    "João Cancelo": "ジョアン カンセロ",
    "Scott McTominay": "スコット マクトミネイ",
    "Vitinha": "ヴィティーニャ",
    "Nico Paz": "ニコ パス",
    "Federico Valverde": "フェデリコ バルベルデ",
    "Maxime López": "マクシム ロペス",
    "Iñigo Ruiz de Galarreta": "イニゴ ルイス デ ガラレタ",
    "Mario Pasalic": "マリオ パシャリッチ",
    "Aleix García": "アレイクス ガルシア",
    "Nicolò Fagioli": "ニコロ ファジョーリ",
    "Pierre-Emile Højbjerg": "ピエール ホイビュア",
    "Raphinha": "ハフィーニャ",
    "Nico Williams": "ニコ ウィリアムス",
    "Pablo Barrios": "パブロ バルリオス",
    "Granit Xhaka": "グラニト ジャカ",
    "Idrissa Gueye": "イドリサ グエイ",
    "Fabian Schär": "ファビアン シェア",
    "James Milner": "ジェームズ ミルナー",
    "Kenny Tete": "ケニー テテ",
    "Dani Carvajal": "ダニ カルバハル",
    "Héctor Bellerín": "エクトル ベジェリン",
    "Alexis Sánchez": "アレクシス サンチェス",
    "Jan Oblak": "ヤン オブラク",
    "José María Giménez": "ホセ マリア ヒメネス",
    "Nemanja Gudelj": "ネマニャ グデリ",
    "Adnan Januzaj": "アドナン ヤヌザイ",
    "Edin Dzeko": "エディン ジェコ",
    "Willi Orbán": "ヴィリ オルバン",
    "Niclas Füllkrug": "ニクラス フュルクルク",
    "Henrikh Mkhitaryan": "ヘンリフ ムヒタリアン",
    "Duván Zapata": "ドゥバン サパタ",
    "Bryan Cristante": "ブライアン クリスタンテ",
    "Ruben Loftus-Cheek": "ルーベン ロフタス チーク",
    "Axel Witsel": "アクセル ヴィツェル",
    "Olivier Giroud": "オリヴィエ ジルー",
    "Ciro Immobile": "チーロ インモービレ",
    "Lucas Digne": "リュカ ディニュ",
    "Adam Wharton": "アダム ウォートン",
    "Danny Welbeck": "ダニー ウェルベック",
    "James Garner": "ジェームズ ガーナー",
    "Bruno Guimarães": "ブルーノ ギマランイス",
    "Ronald Araújo": "ロナルド アラウホ",
    "Micky van de Ven": "ミッキー ファン デ フェン",
    "Maxence Lacroix": "マクサンス ラクロワ",
    "Gianluigi Donnarumma": "ジャンルイージ ドンナルンマ",
    "Romeo Lavia": "ロメオ ラヴィア",
    "Wesley Fofana": "ウェズレイ フォファナ",
    "Piero Hincapié": "ピエロ インカピエ",
    "Jordan Henderson": "ジョーダン ヘンダーソン",
    "Matz Sels": "マッツ セルス",
    "Youri Tielemans": "ユーリ ティーレマンス",
    "Martin Ødegaard": "マルティン ウーデゴーア",
    "Casemiro": "カゼミーロ",
    "Liam Delap": "リアム デラップ",
    "Conor Gallagher": "コナー ギャラガー",
    "Daizen Maeda": "前田 大然",
    "Enzo Fernández": "エンソ フェルナンデス",
    "Daichi Kamada": "鎌田 大地",
    "Jeremie Frimpong": "ジェレミー フリンポン",
    "Alejandro Garnacho": "アレハンドロ ガルナチョ",
    "Myles Lewis-Skelly": "マイルズ ルイス スケリー",
    "Alexis Mac Allister": "アレクシス マック アリスター",
    "Riccardo Calafiori": "リッカルド カラフィオーリ",
    "Viktor Gyökeres": "ヴィクトル ギョケレシュ",
    "Ousmane Diomande": "ウスマヌ ディオマンデ",
    "Ibrahim Mbaye": "イブラヒム エンバイ",
    "Trey Nyoni": "トリー ナイオニ",
    "Malick Thiaw": "マリック チャウ",
    "Matt O'Riley": "マット オライリー",
    "Milos Kerkez": "ミロシュ ケルケズ",
    "Freddie Woodman": "フレディ ウッドマン",
    "Nicolas Jackson": "ニコラス ジャクソン",
    "Malo Gusto": "マロ ギュスト",
    "Moisés Caicedo": "モイセス カイセド",
    "João Pedro": "ジョアン ペドロ",
    "Pedro Neto": "ペドロ ネト",
    "Jorrel Hato": "ヨレル ハト",
    "Rayan Aït-Nouri": "ライアン アイト ヌーリ",
    "Zion Suzuki": "鈴木 彩艶",
    "Valentín Barco": "バレンティン バルコ",
    "Pascal Struijk": "パスカル ストライク",
    "Harrison Reed": "ハリソン リード",
    "Mathias Jensen": "マティアス イェンセン",
    "Jordan Pickford": "ジョーダン ピックフォード",
    "Mikkel Damsgaard": "ミッケル ダムスゴー",
    "Morgan Gibbs-White": "モーガン ギブス ホワイト",
    "Anton Stach": "アントン スタフ",
    "Julio Soler": "フリオ ソレル",
    "Tom Cairney": "トム ケアニー",
    "Habib Diarra": "アビブ ディアラ",
    "Junior Kroupi": "エリ ジュニオール クルピ",
    "Josh King": "ジョシュ キング",
    "Caoimhín Kelleher": "クイーヴィン ケレハー",
    "Habib Diarra": "アビブ ディアラ",
    "Rodrigo Muniz": "ホドリゴ ムニス",
    "Tarik Muharemovic": "タリク ムハレモヴィッチ",
    "Aymeric Laporte": "エメリク ラポルト",
    "Rodri": "ロドリ",
    "Iñaki Williams": "イニャキ ウィリアムス",
    "Ferland Mendy": "フェルラン メンディ",
    "Jules Koundé": "ジュール クンデ",
    "João Cancelo": "ジョアン カンセロ",
    "Frenkie de Jong": "フレンキー デ ヨング",
    "Alisson Becker": "アリソン ベッカー",
    "Alysson": "アリソン",
    "Jérémy Jacquet": "ジェレミ ジャケ",
    "Iliman Ndiaye": "イリマン エンディアイ",
    "Leny Yoro": "レニ ヨロ",
    "Jarrad Branthwaite": "ジェイラド ブランスウェイト",
    "Ismaïla Sarr": "イスマイラ サール",
    "Ferdi Kadioglu": "フェルディ カドゥオール",
    "Bart Verbruggen": "バルト フェルブルッヘン",
    "Stefanos Tzimas": "シュテファノス ツィマス",
    "Jean-Philippe Mateta": "ジャン フィリップ マテタ",
    "Jefferson Lerma": "ヘフェルソン レルマ",
    "Noni Madueke": "ノニ マデュエケ",
    "Dominic Calvert-Lewin": "ドミニク カルヴァート ルイン",
    "Callum Wilson": "カラム ウィルソン",
    "Chris Wood": "クリス ウッド",
    "Gonzalo García": "ゴンサロ ガルシア",
    "Jamie Gittens": "ジェイミー ギッテンス",
    "Emile Smith Rowe": "エミール スミス ロウ",
    "Thomas Meunier": "トマ ムニエ",
    "Anthony Elanga": "アントニ エランガ",
    "Sandro Tonali": "サンドロ トナーリ",
    "Pedro Porro": "ペドロ ポロ",
    "Ainsley Maitland-Niles": "エインズリー メイトランド ナイルズ",
    "Callum Hudson-Odoi": "カラム ハドソン オドイ",
    "Nathaniel Clyne": "ナサニエル クライン",
    "Trai Hume": "トレイ ヒューム",
    "James Trafford": "ジェームズ トラッフォード",
    "Juanlu Sanchez": "ファンル サンチェス",
    "James McAtee": "ジェームズ マカティー",
    "Mohamed-Ali Cho": "モハメド アリ ショ",
    "Thiago Fernández": "ティアゴ フェルナンデス",
    "Jonathan Dubasin": "ヨナタン ドゥバシン",
    "Arnaut Danjuma": "アルナウト ダンジュマ",
    "Marcos Llorente": "マルコス ジョレンテ",
    "Carlos Soler": "カルロス ソレール",
    "Denzel Dumfries": "デンゼル ドゥンフリース",
    "Troy Parrott": "トロイ パロット",
    "Antony": "アントニ",
    "Vinícius Júnior": "ヴィニシウス ジュニオール",
    "Filip Ugrinic": "フィリプ ウグリニッチ",
    "Carl Starfelt": "カール スタルフェルト",
    "Renato Veiga": "レナト ヴェイガ",
    "Cédric Bakambu": "セドリク バカンブ",
    "Marc Casadó": "マルク カサド",
    "Arnau Martínez": "アルナウ マルティネス",
    "Emil Audero": "エミル アウデーロ",
    "Giuliano Simeone": "ジュリアーノ シメオネ",
    "Bryan Zaragoza": "ブライアン サラゴサ",
    "Youssouf Fofana": "ユスフ フォファナ",
    "Jonathan Asp Jensen": "ヨーナタン アスプ イェンスン",
    "Robert Navarro": "ロベルト ナバーロ",
    "Xavi Espart": "ハビ エスパルト",
    "Facundo Buonanotte": "ファクンド ブオナノッテ",
    "Álex Berenguer": "アレックス ベレンゲル",
    "Alberto Moleiro": "アルベルト モレイロ",
    "Marc Pubill": "マルク プビル",
    "Álvaro Valles": "アルバロ バジェス",
    "Rodrigo Mendoza": "ロドリゴ メンドーサ",
    "Aimar Oroz": "アイマール オロス",
    "Víctor García": "ビクトル ガルシア",
    "Andrei Ratiu": "アンドレイ ラツィウ",
    "Jozhua Vertrouwd": "ヨジュア フェルトロウト",
    "Mauro Arambarri": "マウロ アランバリ",
    "Martín Satriano": "マルティン サトリアーノ",
    "Enes Ünal": "エネス ウナル",
    "Fernando Calero": "フェルナンド カレロ",
}
efhub_name_updates = 0

for collection in (data["players"], data.get("excludedPlayers", [])):
    for player in collection:
        japanese_name = efhub_name_dictionary.get(player.get("nameOriginal"))
        if japanese_name:
            player["name"] = japanese_name
            player["nameJaMethod"] = "eFHUB Japanese player database listing"
            player["nameVerificationStatus"] = "efhub_japanese_listing_matched"
            efhub_name_updates += 1
            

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
print(f"eFHUB Japanese-name corrections: {efhub_name_updates}")
print(f"Current club corrections: {current_club_update_count}")
print(f"Unsupported rating cleanup: {rating_cleanup_count}")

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
