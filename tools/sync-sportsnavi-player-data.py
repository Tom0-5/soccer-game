#!/usr/bin/env python3
import json, re, time, unicodedata, sys
from collections import defaultdict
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

def parse_j_team(league, url):
    soup = get(url)
    team = get_team_name(soup)
    roster = []
    current_pos = None
    # The directory groups links beneath GK/DF/MF/FW headings.
    for node in soup.find_all(["h2","h3","a"]):
        if node.name in ("h2","h3"):
            t = page_text(node)
            if t in ("GK","DF","MF","FW"):
                current_pos = t
        elif node.name == "a" and current_pos and re.search(r"/players/\d+", node.get("href","")):
            href = urljoin(BASE, node["href"])
            roster.append({"profile":href,"pos":current_pos,"team":team,"league":league})
    uniq = {}
    for x in roster: uniq[x["profile"]] = x
    out=[]
    for x in uniq.values():
        try:
            ps = get(x["profile"])
            text = page_text(ps)
            h = ps.find(["h1","h2"])
            name = page_text(h) if h else ""
            # Profile labels are displayed as consecutive label/value blocks.
            dobm = re.search(r"生年月日（満年齢）\s*(\d{4}年\d{1,2}月\d{1,2}日|\d{4}/\d{1,2}/\d{1,2})", text)
            natm = re.search(r"国籍\s*([^\s]+)", text)
            num = None
            path = urlparse(x["profile"]).path
            # Shirt number appears immediately after player name in profile page.
            if h:
                nxt = h.find_next(string=True)
                for el in h.find_all_next(["p","div","span"], limit=5):
                    mm = re.search(r"^\s*(\d{1,2})\s*$", page_text(el))
                    if mm: num = mm.group(1); break
            dob, age = age_from_dob(dobm.group(1) if dobm else "")
            if name and dob and age is not None and natm:
                out.append({"name":name,"birthDate":dob,"age":age,"nationality":natm.group(1),
                            "pos":x["pos"],"club":x["team"],"league":league,"source":x["profile"]})
        except Exception as e:
            print("PROFILE_ERROR", x["profile"], str(e)[:160], file=sys.stderr)
    return out

def parse_europe_team(league, url):
    soup = get(url)
    team = get_team_name(soup)
    out=[]
    for table in soup.find_all("table"):
        rows=table.find_all("tr")
        if not rows: continue
        headers=[page_text(c) for c in rows[0].find_all(["th","td"])]
        if not any("生年月日" in h for h in headers) or not any("国籍" in h for h in headers):
            continue
        for row in rows[1:]:
            cells=row.find_all(["td","th"])
            if len(cells)<6: continue
            vals=[page_text(c) for c in cells]
            pos, shirt, name, dobtxt, _, nationality = vals[:6]
            a=cells[2].find("a",href=True)
            if not name or pos not in ("GK","DF","MF","FW"): continue
            dob,age=age_from_dob(dobtxt)
            if not dob or age is None or not nationality: continue
            out.append({"name":name,"birthDate":dob,"age":age,"nationality":nationality,
                        "pos":pos,"shirtNumber":shirt,"club":team,"league":league,
                        "source":urljoin(BASE,a["href"]) if a else url})
    return out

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
        game_index[(p.get("league"),norm(p.get("name")))].append(p)
    matched=0; ambiguous=0; unmatched=0; changed=0
    for key, srcs in source_index.items():
        unique_src={(x["birthDate"],x["club"],x["pos"],x["nationality"]):x for x in srcs}
        targets=game_index.get(key,[])
        if len(unique_src)!=1 or len(targets)!=1:
            if targets: ambiguous+=len(targets)
            continue
        src=list(unique_src.values())[0]; p=targets[0]
        matched+=1
        updates={
            "age":src["age"],"birthDate":src["birthDate"],"ageAsOf":AS_OF.isoformat(),
            "ageSource":"Sportsnavi "+src["source"],"ageVerified":True,
            "nationality":src["nationality"],"pos":src["pos"],
            "sportsnaviPosition":src["pos"],"positionSource":"Sportsnavi "+src["source"],
            "positionVerified":True,"sportsnaviClub":src["club"],
            "sportsnaviLeague":src["league"],"sportsnaviName":src["name"],
            "sportsnaviVerifiedAt":AS_OF.isoformat()
        }
        if src.get("shirtNumber"):
            updates["shirtNumber"]=str(src["shirtNumber"])
        if src["league"].startswith("J"):
            updates["club"]=p.get("club") if p.get("club") and norm(p.get("club")) not in ("","未確認") else src["club"]
            updates["league"]=src["league"]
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
        "errors":errors
    }
    Path("docs").mkdir(exist_ok=True)
    Path("docs/sportsnavi-player-sync-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SUMMARY",json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
