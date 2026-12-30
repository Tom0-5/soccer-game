#!/usr/bin/env python3
"""Download individually reusable footballer photos from Wikimedia Commons."""
from __future__ import annotations
import argparse, json, mimetypes, re, sys, time, unicodedata
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "index.html"
OUT = ROOT / "assets" / "player-photos"
MANIFEST = OUT / "photo-manifest.json"
API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "ClubManagerSimPlayerPhotoCollector/1.0 (personal game project)"
ALLOWED = {"cc0", "cc-by-1-0", "cc-by-2-0", "cc-by-2-5", "cc-by-3-0", "cc-by-4-0",
           "cc-by-sa-1-0", "cc-by-sa-2-0", "cc-by-sa-2-5", "cc-by-sa-3-0", "cc-by-sa-4-0",
           "public-domain", "pd", "pd-old", "pd-us", "pd-art"}

def norm(value):
    value = unicodedata.normalize("NFKD", value or "").casefold()
    return "".join(ch for ch in value if ch.isalnum())

def stable_player_id(player):
    # Jリーグの埋め込みデータにはplayerId/nameOriginalがないため、
    # リーグ・クラブ・選手名から再現可能なIDを作る。
    identity = "|".join(norm(player.get(key, "")) for key in ("league", "club", "name"))
    if not identity.strip("|"):
        return ""
    import hashlib
    return "local-" + hashlib.sha1(identity.encode("utf-8")).hexdigest()[:16]

def api(params):
    url = API + "?" + urlencode({"format": "json", "formatversion": 2, **params})
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=30) as response:
        return json.load(response)

def load_players():
    source = HTML.read_text(encoding="utf-8")
    start = source.index("const EMBEDDED_MARKET_DATA")
    end = source.index("let REAL_MARKET_POOL", start)
    match = re.search(r"const EMBEDDED_MARKET_DATA\s*=\s*(\{[\s\S]*\});?\s*$", source[start:end])
    if not match:
        raise RuntimeError("Could not parse EMBEDDED_MARKET_DATA")
    return json.loads(match.group(1))["players"]

def accepted_license(meta):
    short = (meta.get("LicenseShortName", {}).get("value") or "").strip().casefold()
    url = (meta.get("LicenseUrl", {}).get("value") or "").casefold()
    compact = re.sub(r"[^a-z0-9]+", "-", short).strip("-")
    if any(x in compact for x in ("noncommercial", "non-commercial", "no-derivatives")):
        return False
    if "creativecommons.org/licenses/by-nc" in url or "creativecommons.org/licenses/by-nd" in url:
        return False
    # Commons commonly labels these as "CC BY-SA 4.0" / "CC BY 4.0".
    return compact in ALLOWED or "creativecommons.org/publicdomain/" in url

def find_photo(player):
    query = (player.get("nameOriginal") or player.get("name") or "").strip()
    if not query:
        return None
    results = api({"action":"query","list":"search","srnamespace":6,"srlimit":12,
                   "srsearch":f'filetype:bitmap "{query}"'}).get("query",{}).get("search",[])
    wanted = norm(query)
    for result in results:
        title = result.get("title","")
        stem = re.sub(r"\.[^.]+$", "", title.split(":",1)[-1])
        if not wanted or wanted not in norm(stem):
            continue
        pages = api({"action":"query","titles":title,"prop":"imageinfo",
                     "iiprop":"url|size|mime|extmetadata","iiurlwidth":640}).get("query",{}).get("pages",[])
        if not pages:
            continue
        info = pages[0].get("imageinfo",[{}])[0]
        meta = info.get("extmetadata",{})
        if info.get("mime","").split("/")[0] != "image" or info.get("width",0) < 180 or info.get("height",0) < 180:
            continue
        if not accepted_license(meta):
            continue
        return {"title":title,"url":info.get("thumburl") or info.get("url"),
                "filePage":"https://commons.wikimedia.org/wiki/"+title.replace(" ","_"),
                "license":meta.get("LicenseShortName",{}).get("value",""),
                "licenseUrl":meta.get("LicenseUrl",{}).get("value",""),
                "artist":meta.get("Artist",{}).get("value",""),
                "credit":meta.get("Credit",{}).get("value",""),"mime":info.get("mime","")}
    return None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--league",default="all")
    parser.add_argument("--limit",type=int,default=0)
    parser.add_argument("--delay",type=float,default=0.35)
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    players=load_players()
    if args.league != "all":
        players=[p for p in players if p.get("league")==args.league]
    if args.limit:
        players=players[:args.limit]
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    found=skipped=failed=0
    for index,player in enumerate(players,1):
        pid=str(player.get("playerId") or stable_player_id(player))
        if not pid:
            skipped+=1
            continue
        if pid in manifest and (OUT/manifest[pid].get("file","")).is_file():
            skipped+=1
            continue
        try:
            photo=find_photo(player)
            if not photo:
                skipped+=1
                print(f"[{index}/{len(players)}] NO PHOTO {player.get('name')}",flush=True)
                continue
            req=Request(photo["url"],headers={"User-Agent":USER_AGENT})
            with urlopen(req,timeout=45) as response:
                data=response.read()
            ext=mimetypes.guess_extension(photo["mime"]) or ".jpg"
            if ext==".jpe": ext=".jpg"
            filename=f"{pid}{ext}"
            (OUT/filename).write_bytes(data)
            manifest[pid]={"file":filename,"name":player.get("name"),"nameOriginal":player.get("nameOriginal"),
                           "club":player.get("club"),"league":player.get("league"),"source":photo["filePage"],
                           "sourceTitle":photo["title"],"license":photo["license"],"licenseUrl":photo["licenseUrl"],
                           "artist":photo["artist"],"credit":photo["credit"]}
            found+=1
            print(f"[{index}/{len(players)}] SAVED {player.get('name')} -> {filename} ({photo['license']})",flush=True)
        except Exception as exc:
            failed+=1
            print(f"[{index}/{len(players)}] ERROR {player.get('name')}: {exc}",file=sys.stderr,flush=True)
        if index%25==0:
            MANIFEST.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        time.sleep(max(0.1,args.delay))
    MANIFEST.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"processed":len(players),"saved":found,"already_or_unavailable":skipped,
                      "errors":failed,"manifest_entries":len(manifest)},ensure_ascii=False))

if __name__=="__main__":
    main()
