#!/usr/bin/env python3
import json, re, time, unicodedata, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

BASE = "https://soccer.yahoo.co.jp"
AS_OF = date(2026, 12, 31)
LEAGUES = {
    "J1": "/jleague/category/j1/teams",
    "J2": "/jleague/category/j2/teams",
    "J3": "/jleague/category/j3/teams",
    "Premier League": "/ws/category/eng/teams",
    "La Liga": "/ws/category/esp/teams",
    "Bundesliga": "/ws/category/ger/teams",
    "Serie A": "/ws/category/ita/teams",
    "Ligue 1": "/ws/category/fra/teams",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PlayerDataAudit/1.0)"}
session = requests.Session()
session.headers.update(HEADERS)
cache = {}

def get(url):
    url = urljoin(BASE, url)
    if url in cache:
        return cache[url]
    for attempt in range(4):
        try:
            r = session.get(url, timeout=30)
            r.raise_for_status()
            if "text/html" not in r.headers.get("content-type", ""):
                raise RuntimeError("not HTML")
            cache[url] = BeautifulSoup(r.text, "html.parser")
            time.sleep(0.15)
            return cache[url]
        except Exception:
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))

def norm(s):
    s = unicodedata.normalize("NFKC", str(s or "")).lower()
    return re.sub(r"[\s　・･.'’\-‐‑–—_]+", "", s)

def age_from_dob(s):
    m = re.search(r"(\d{4})[年/.-](\d{1,2})[月/.-](\d{1,2})", s or "")
    if not m:
        return None, None
    y, mo, d = map(int, m.groups())
    try:
        dob = date(y, mo, d)
    except ValueError:
        return None, None
    age = AS_OF.year - y - ((AS_OF.month, AS_OF.day) < (mo, d))
    return dob.isoformat(), age

def page_text(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True))

def clean_display_name(value):
    value = unicodedata.normalize("NFKC", str(value or "")).strip()
    value = re.sub(r"\s+", " ", value)
    if not value or any(unicodedata.category(ch) in ("Cc", "Cs", "Co") or ch == "\ufffd" for ch in value):
        return None
    if re.search(r"[ÃÂãâï¿½]", value) or len(value) > 80:
        return None
    return value

def preferred_display_name(sportsnavi_name, existing_name):
    # Sportsnavi's published Japanese display name is preferred. Never manufacture
    # kana from Latin text; if the source is corrupted, retain only a clean existing label.
    return clean_display_name(sportsnavi_name) or clean_display_name(existing_name)

def looks_mojibake(value):
    value = str(value or "")
    return ("\\ufffd" in value or
            bool(re.search(r"[ÃÂãâï¿½]", value)) or
            any(unicodedata.category(ch) in ("Cc", "Cs", "Co") for ch in value))

def team_links(soup, league):
    links = {}
    if league.startswith("J"):
        pat = re.compile(r"/jleague/category/" + league.lower() + r"/teams/\d+/directory")
    else:
        code = {"Premier League":"eng","La Liga":"esp","Bundesliga":"ger","Serie A":"ita","Ligue 1":"fra"}[league]
        pat = re.compile(r"/ws/category/" + code + r"/teams/\d+/(?:players|directory)")
    for a in soup.find_all("a", href=True):
        href = a["href"].split("?")[0]
        if pat.search(href):
            links[href] = True
    return list(links)

def get_team_name(soup):
    for h in soup.find_all(["h1","h2"]):
        t = page_text(h)
        if t and ("選手" not in t and "監督" not in t):
            return t[:100]
    return ""

def parse_profile(x):
    try:
        ps = get(x["profile"])
        text = page_text(ps)
        h = ps.find(["h1","h2"])
        name = page_text(h) if h else ""
        dobm = re.search(r"生年月日(?:（満年齢）)?\s*(\d{4}年\d{1,2}月\d{1,2}日|\d{4}/\d{1,2}/\d{1,2})", text)
        natm = re.search(r"国籍\s*([^\s]+)", text)
        dob, age = age_from_dob(dobm.group(1) if dobm else "")
        if name and dob and age is not None and natm:
            return {"name":name,"birthDate":dob,"age":age,"nationality":natm.group(1),
                    "pos":x["pos"],"club":x["team"],"league":x["league"],"source":x["profile"]}
    except Exception as e:
        print("PROFILE_ERROR", x["profile"], str(e)[:160], file=sys.stderr, flush=True)
    return None

def parse_j_team(league, url):
    soup = get(url)
    team = get_team_name(soup)
    roster = []
    current_pos = None
    for node in soup.find_all(["h2","h3","a"]):
        if node.name in ("h2","h3"):
            t = page_text(node)
            if t in ("GK","DF","MF","FW"):
                current_pos = t
        elif node.name == "a" and current_pos and re.search(r"/players/\d+", node.get("href","")):
            href = urljoin(BASE, node["href"])
            roster.append({"profile":href,"pos":current_pos,"team":team,"league":league})
    uniq = {x["profile"]:x for x in roster}
    out=[]
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures=[pool.submit(parse_profile,x) for x in uniq.values()]
        for fut in as_completed(futures):
            row=fut.result()
            if row: out.append(row)
    return out

def parse_europe_team(league, url):
    # Sportsnavi uses the same GK/DF/MF/FW directory structure for overseas clubs and J.League.
    return parse_j_team(league, url)

def extract_market(html):
    marker="const EMBEDDED_MARKET_DATA = "
    start=html.find(marker)
    if start<0: raise RuntimeError("embedded data marker not found")
    start += len(marker)
    depth=0; in_string=False; escaped=False; end=None
    for i in range(start,len(html)):
        ch=html[i]
        if in_string:
            if escaped: escaped=False
            elif ch=="\\": escaped=True
            elif ch=='"': in_string=False
        else:
            if ch=='"': in_string=True
            elif ch=="{": depth+=1
            elif ch=="}":
                depth-=1
                if depth==0: end=i+1; break
    if end is None: raise RuntimeError("embedded JSON end not found")
    return start,end,json.loads(html[start:end])

def main():
    path=Path("index.html")
    html=path.read_text(encoding="utf-8")
    start,end,data=extract_market(html)
    all_rows=[]
    team_counts={}
    errors=[]
    for league,index_url in LEAGUES.items():
        print("LEAGUE",league,flush=True)
        try:
            soup=get(index_url)
            teams=team_links(soup,league)
            team_counts[league]=len(teams)
            print("TEAMS",league,len(teams),flush=True)
            for url in teams:
                try:
                    if league.startswith("J"):
                        rows=parse_j_team(league,url)
                    else:
                        rows=parse_europe_team(league,url)
                    all_rows.extend(rows)
                    print("TEAM",league,url,"PLAYERS",len(rows),flush=True)
                except Exception as e:
                    errors.append({"league":league,"url":url,"error":str(e)[:300]})
                    print("TEAM_ERROR",league,url,str(e)[:200],file=sys.stderr,flush=True)
        except Exception as e:
            errors.append({"league":league,"url":index_url,"error":str(e)[:300]})
    # Match by exact normalized Sportsnavi name + league; only unique source and game records.
    source_index=defaultdict(list)
    for r in all_rows:
        source_index[(r["league"],norm(r["name"]))].append(r)
    game_index=defaultdict(list)
    for p in data["players"]:
        if looks_mojibake(p.get("name")):
            mojibake_existing += 1
        game_index[(p.get("league"),norm(p.get("name")))].append(p)
    matched=0; ambiguous=0; unmatched=0; changed=0; mojibake_existing=0; rejected_source_names=0
    for key, srcs in source_index.items():
        unique_src={(x["birthDate"],x["club"],x["pos"],x["nationality"]):x for x in srcs}
        targets=game_index.get(key,[])
        if len(unique_src)!=1 or len(targets)!=1:
            if targets: ambiguous+=len(targets)
            continue
        src=list(unique_src.values())[0]; p=targets[0]
        matched+=1
        display_name = preferred_display_name(src["name"], p.get("name"))
        if not clean_display_name(src["name"]):
            rejected_source_names += 1
        updates={
            "name":display_name or p.get("name"),
            "nameJaMethod":"Sportsnavi official display (DAZN cross-check pending)",
            "nameSource":"Sportsnavi "+src["source"],
            "nameOriginal":p.get("nameOriginal") or p.get("nameEn") or p.get("name"),
            "nameVerified":bool(display_name and not looks_mojibake(display_name)),
            "nameReviewStatus":"Sportsnavi verified; DAZN cross-check pending",
            "age":src["age"],"birthDate":src["birthDate"],"ageAsOf":AS_OF.isoformat(),
            "ageSource":"Sportsnavi "+src["source"],"ageVerified":True,
            "nationality":src["nationality"],"pos":src["pos"],
            "sportsnaviPosition":src["pos"],"positionSource":"Sportsnavi "+src["source"],
            "positionVerified":True,"sportsnaviClub":src["club"],
            "sportsnaviLeague":src["league"],"sportsnaviName":src["name"],
            "sportsnaviVerifiedAt":AS_OF.isoformat(),"league":src["league"]
        }
        if src.get("shirtNumber"):
            updates["shirtNumber"]=str(src["shirtNumber"])
        # Infer the game's existing canonical club label from several independently matched
        # players on the same Sportsnavi club. Avoid replacing it with a Japanese display alias.
        same_team=[g for g in data["players"] if g.get("league")==src["league"] and
                   norm(g.get("sportsnaviClub"))==norm(src["club"]) and g.get("club")]
        canonical=defaultdict(int)
        for g in same_team: canonical[g["club"]]+=1
        if canonical:
            best=sorted(canonical.items(), key=lambda kv:(-kv[1],kv[0]))
            if len(best)==1 or best[0][1]>best[1][1]:
                updates["club"]=best[0][0]
        elif p.get("club") and norm(p.get("club")) not in ("","未確認"):
            updates["club"]=p["club"]
        for k,v in updates.items():
            if p.get(k)!=v:
                p[k]=v; changed+=1
        p["sourceTeamAsOf"]=AS_OF.isoformat()
    # preserve original game data on all non-unique/unmatched records
    out=json.dumps(data,ensure_ascii=False,separators=(",",":"))
    html=html[:start]+out+html[end:]
    path.write_text(html,encoding="utf-8")
    report={
        "asOf":AS_OF.isoformat(),"source":"Sportsnavi","teamsByLeague":team_counts,
        "sportsnaviRosterRows":len(all_rows),"uniqueMatchedPlayers":matched,
        "ambiguousMatches":ambiguous,"changedFields":changed,
        "existingMojibakeNames":mojibake_existing,"rejectedSourceNames":rejected_source_names,
        "namePolicy":"Sportsnavi Japanese display name first; DAZN cross-check pending; no automatic transliteration",
        "errors":errors
    }
    Path("docs").mkdir(exist_ok=True)
    Path("docs/sportsnavi-player-sync-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SUMMARY",json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()

# Re-run after correcting shared overseas directory parsing.
