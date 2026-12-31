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
    # Name-only verification: update the independent registry, never index.html.
    registry_path = Path("data/player-names.json")
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    all_rows = []
    team_counts = {}
    errors = []
    for league, index_url in LEAGUES.items():
        print("LEAGUE", league, flush=True)
        try:
            soup = get(index_url)
            teams = team_links(soup, league)
            team_counts[league] = len(teams)
            print("TEAMS", league, len(teams), flush=True)
            for url in teams:
                try:
                    rows = parse_j_team(league, url)
                    all_rows.extend(rows)
                    print("TEAM", league, url, "PLAYERS", len(rows), flush=True)
                except Exception as e:
                    errors.append({"league": league, "url": url, "error": str(e)[:300]})
                    print("TEAM_ERROR", league, url, str(e)[:200], file=sys.stderr, flush=True)
        except Exception as e:
            errors.append({"league": league, "url": index_url, "error": str(e)[:300]})
            print("LEAGUE_ERROR", league, str(e)[:200], file=sys.stderr, flush=True)

    source_index = defaultdict(list)
    for row in all_rows:
        source_index[(row["league"], norm(row["team"]), norm(row["name"]))].append(row)
    registry_index = defaultdict(list)
    for item in registry["players"]:
        # Registry keys preserve the original game name as the stable identity.
        parts = item.get("playerKey", "").split("::", 3)
        if len(parts) == 4:
            registry_index[(parts[0], norm(parts[1]), norm(parts[3]))].append(item)

    matched = ambiguous = changed = rejected = 0
    verified_at = AS_OF.isoformat()
    for key, sources in source_index.items():
        unique_sources = {(x["name"], x["club"], x["source"]): x for x in sources}
        targets = registry_index.get(key, [])
        if len(unique_sources) != 1 or len(targets) != 1:
            if targets:
                ambiguous += len(targets)
            continue
        src = list(unique_sources.values())[0]
        item = targets[0]
        clean = clean_display_name(src["name"])
        if not clean:
            rejected += 1
            continue
        matched += 1
        fields = {
            "displayName": clean,
            "sportsnaviName": clean,
            "nameSource": "Sportsnavi official player profile",
            "verificationStatus": "sportsnavi_verified_dazn_pending",
            "sportsnaviVerifiedAt": verified_at,
            "sportsnaviSourceUrl": src["source"],
        }
        for field, value in fields.items():
            if item.get(field) != value:
                item[field] = value
                changed += 1
        # Persist the growing verified set as soon as this record is matched.
        registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("VERIFIED_NAME", item["playerKey"], "=>", clean, flush=True)

    registry["generatedAt"] = verified_at
    registry["lastSync"] = {
        "source": "Sportsnavi",
        "matched": matched,
        "changedFields": changed,
        "ambiguous": ambiguous,
        "rejected": rejected,
    }
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Rebuild browser runtime from the registry; the game applies displayName only.
    mapping = {}
    for item in registry["players"]:
        key = item.get("playerKey")
        name = item.get("displayName")
        if key and isinstance(name, str) and name.strip():
            mapping[key] = {k: item.get(k) for k in (
                "displayName", "originalName", "sportsnaviName", "daznName",
                "nameSource", "verificationStatus"
            )}
    Path("data/player-names.js").write_text(
        "/* Generated from player-names.json; player-name fields only. */\n"
        "window.PLAYER_NAME_DATA = " + json.dumps(mapping, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    report = {
        "asOf": verified_at,
        "source": "Sportsnavi",
        "teamsByLeague": team_counts,
        "sportsnaviRosterRows": len(all_rows),
        "uniqueMatchedPlayers": matched,
        "ambiguousMatches": ambiguous,
        "changedFields": changed,
        "rejectedSourceNames": rejected,
        "scope": "Player display-name registry only; index.html and all non-name player fields are untouched.",
        "errors": errors,
    }
    Path("docs").mkdir(exist_ok=True)
    Path("docs/sportsnavi-player-name-sync-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("SUMMARY", json.dumps(report, ensure_ascii=False), flush=True)

if __name__=="__main__":
    main()

# Re-run after correcting shared overseas directory parsing.
