# -*- coding: utf-8 -*-
"""Fetch current TFT ranked profile summaries for all configured accounts."""
import html, json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

ACCOUNTS = [
    ("95953928del#KR1", "배수찬"), ("도끼든깡패#KR1", "동현우"),
    ("경기도불짜장#kr01", "동현우"), ("야무진구#KR1", "이승훈"),
    ("꼬u면너가정글해#KR1", "이승훈"), ("숟가락얹기장인#서폿차이", "박진성"),
    ("과학학원장#KR1", "박진성"), ("난피하고넌맞고#hosu", "이수호"),
]
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "site", "tft-data.json")
KST = timezone(timedelta(hours=9))
TIERS = [("IRON","아이언"),("BRONZE","브론즈"),("SILVER","실버"),("GOLD","골드"),
         ("PLATINUM","플래티넘"),("EMERALD","에메랄드"),("DIAMOND","다이아몬드"),
         ("MASTER","마스터"),("GRANDMASTER","그랜드마스터"),("CHALLENGER","챌린저")]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"

def parse_rank(page):
    # OP.GG exposes the active profile summary in its page metadata.
    candidates = re.findall(r'<meta[^>]+(?:name|property)="(?:description|og:description|og:title)"[^>]+content="([^"]*)"', page, re.I)
    candidates += re.findall(r'<title[^>]*>(.*?)</title>', page, re.I | re.S)
    for raw in candidates:
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw)).replace("&middot;", " ")
        for en, ko in TIERS:
            m = re.search(r"\b" + en + r"\b(?:\s+(I{1,3}|IV|[1-4]))?\s*[,· ]*\s*(\d[\d,]*)\s*LP", text, re.I)
            if not m:
                m = re.search(ko + r"\s*(I{1,3}|IV|[1-4])?\s*[,· ]*\s*(\d[\d,]*)\s*LP", text)
            if m:
                label = (m.group(1) or "").upper()
                div = {"IV":4,"III":3,"II":2,"I":1}.get(label, int(label) if label.isdigit() else 0)
                lp = int(m.group(2).replace(",",""))
                tier_i = [x[0] for x in TIERS].index(en)
                score = (tier_i * 400 + ((4-div)*100 if tier_i < 7 and div else 0) + lp)
                return {"tier":en,"tierKo":ko,"div":div,"lp":lp,"score":score}, f"{ko}{(' '+str(div)) if div else ''} · {lp} LP"
        if re.search(r"언랭크|Unranked", text, re.I):
            return None, "언랭크"
    return None, None

def fetch(riot_id, person, old):
    name, tag = riot_id.split("#", 1)
    slug = urllib.parse.quote(name + "-" + tag, safe="")
    url = "https://op.gg/ko/tft/summoners/kr/" + slug
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8","replace")
    rank, label = parse_rank(page)
    result = {"id":riot_id,"name":name,"tag":tag,"person":person,"url":url,
              "rank":rank,"rankText":label or "랭크 정보를 찾지 못함","ranked":rank is not None,
              "set":old.get("set","19"),"previousSet":old.get("previousSet"),
              "previousRank":old.get("previousRank"),"previousRankText":old.get("previousRankText")}
    # Keep any historic set record already collected in the published dataset.
    return result

def key(a):
    r=a.get("rank") or {}
    return a.get("set"),r.get("tier"),r.get("div"),r.get("lp"),a.get("rankText")

def main():
    os.makedirs(os.path.dirname(DATA),exist_ok=True)
    try:
        previous=json.load(open(DATA,encoding="utf-8"))
    except Exception:
        previous={"accounts":[],"events":[]}
    old={a["id"]:a for a in previous.get("accounts",[])}
    now=datetime.now(KST).isoformat(timespec="seconds")
    accounts=[]; changed=[]
    for rid,person in ACCOUNTS:
        try:
            a=fetch(rid,person,old.get(rid,{}))
            if rid in old and key(a)!=key(old[rid]):
                changed.append(rid)
                previous.setdefault("events",[]).insert(0,{"t":now,"id":rid,"from":old[rid].get("rankText"),"to":a.get("rankText")})
        except Exception as e:
            a=dict(old.get(rid,{"id":rid,"name":rid.split("#")[0],"tag":rid.split("#")[1],"person":person,"rank":None,"rankText":"조회 실패","ranked":False}))
            a["error"]=str(e)
        accounts.append(a)
        time.sleep(1)
    out={"checkedAt":now,"changedLastCheck":changed,"accounts":accounts,"events":previous.get("events",[])[:100]}
    with open(DATA,"w",encoding="utf-8") as f: json.dump(out,f,ensure_ascii=False,separators=(",",":"))
    print(("CHANGED: "+", ".join(changed)) if changed else "NO_CHANGE")

if __name__=="__main__": main()
