# -*- coding: utf-8 -*-
"""6명(7계정) 솔랭 조회 -> site/data.json 생성. 이전 data.json과 비교해 바뀐 계정을 표시한다.
마지막 줄: 'CHANGED: ...' 또는 'NO_CHANGE'."""
import html, io, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ACCOUNTS = [
    ("95953928del#KR1", "배수찬"),
    ("도끼든깡패#KR1", "동현우"),
    ("경기도불짜장#kr01", "동현우"),
    ("야무진구#KR1", "이승훈"),
    ("꼬u면너가정글해#KR1", "이승훈"),
    ("숟가락얹기장인#서폿차이", "박진성"),
    ("과학학원장#KR1", "박진성"),
    ("난피하고넌맞고#hosu", "이수호"),
]
# 문파 서열 (위에서 아래 순)
SECT = [{"role": "사부", "person": "동현우"}, {"role": "사형", "person": "이승훈"}, {"role": "사제", "person": "배수찬"}]
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
DATA = os.path.join(SITE, "data.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
KST = timezone(timedelta(hours=9))

TIERS_KO = ["아이언", "브론즈", "실버", "골드", "플래티넘", "에메랄드", "다이아몬드", "마스터", "그랜드마스터", "챌린저"]
TIERS_EN = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]


def score(ti, div, lp):
    if ti >= 7:  # 마스터 이상은 단계 없음
        return 7 * 400 + lp
    return ti * 400 + (4 - div) * 100 + lp


def parse_tier(text):
    """'플래티넘 2 10 LP' -> dict"""
    if not text:
        return None
    m = re.match(r"(\S+)(?:\s+(\d))?\s+(-?\d+)\s*LP", text.strip())
    if not m or m.group(1) not in TIERS_KO:
        return None
    ti = TIERS_KO.index(m.group(1))
    div = int(m.group(2)) if m.group(2) else 0
    lp = int(m.group(3))
    return {"tier": TIERS_EN[ti], "tierKo": m.group(1), "div": div, "lp": lp, "score": score(ti, div or 1, lp)}


def decode_payload(page):
    out = []
    for c in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', page, re.S):
        try:
            out.append(json.loads('"' + c + '"'))
        except Exception:
            pass
    return "".join(out)


def grab(payload, key):
    i = payload.find('"' + key + '":')
    if i < 0:
        return None
    j = i + len(key) + 3
    try:
        return json.JSONDecoder().raw_decode(payload[j:])[0]
    except Exception:
        return None


def fetch(riot_id):
    name, tag = riot_id.split("#")
    url = "https://op.gg/ko/lol/summoners/kr/" + urllib.parse.quote(f"{name}-{tag}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    page = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
    m = re.search(r'og:description" content="([^"]*)', page)
    if not m:
        raise RuntimeError("no description")
    parts = [p.strip() for p in html.unescape(m.group(1)).split(" / ")]
    d = {"url": url, "rank": None, "wins": 0, "losses": 0}
    if len(parts) >= 2:
        d["rank"] = parse_tier(parts[1])
        d["rankText"] = parts[1]
    if len(parts) >= 3:
        r = re.search(r"(\d+)승\s*(\d+)패", parts[2])
        if r:
            d["wins"], d["losses"] = int(r.group(1)), int(r.group(2))

    # 최근 경기 (JSON-LD)
    d["matches"] = []
    for s in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            g = json.loads(s).get("@graph", [])
        except Exception:
            continue
        for node in g:
            if node.get("dateModified") and "updatedAt" not in d:
                d["updatedAt"] = node["dateModified"]
            if node.get("@type") == "ItemList":
                for it in node.get("itemListElement", []):
                    item = it.get("item", {})
                    p = {x.get("name"): x.get("value") for x in item.get("additionalProperty", [])}
                    d["matches"].append({
                        "t": item.get("startTime"), "q": p.get("queueType"), "c": p.get("champion"),
                        "r": p.get("result"), "k": p.get("kills"), "d": p.get("deaths"), "a": p.get("assists"),
                        "cs": p.get("cs"), "op": p.get("opScore"), "opRank": p.get("opScoreRank"),
                    })

    payload = decode_payload(page)
    # LP 기록
    d["lp"] = []
    for h in grab(payload, "lpHistories") or []:
        ti_ = h.get("tier_info") or {}
        tier = ti_.get("tier")
        if tier not in TIERS_EN:
            continue
        ti = TIERS_EN.index(tier)
        lab = ti_.get("label") or ""
        dm = re.search(r"(\d)\s*$", lab)
        div = int(dm.group(1)) if dm and ti < 7 else 0
        lp = ti_.get("lp") or 0
        d["lp"].append({"t": h.get("created_at"), "tier": tier, "div": div, "lp": lp, "score": score(ti, div or 1, lp)})
    # 챔피언 통계 (랭크 전체: 솔랭+자랭)
    d["champs"] = []
    for c in grab(payload, "initialChampionStats") or []:
        k = c.get("kda") or {}
        row = {"name": c.get("name"), "play": c.get("play"), "win": c.get("win"), "lose": c.get("lose"),
               "wr": c.get("win_rate"), "kda": k.get("kda"), "k": k.get("avg_kill"), "d": k.get("avg_death"),
               "a": k.get("avg_assist"), "csm": c.get("cs_per_min")}
        if c.get("is_all_champions"):
            row["name"] = "전체"
            d["all"] = row
        else:
            d["champs"].append(row)
    d["champs"] = d["champs"][:10]
    return d


def key(a):
    r = a.get("rank") or {}
    return (r.get("tier"), r.get("div"), r.get("lp"), a.get("wins"), a.get("losses"))


def main():
    os.makedirs(SITE, exist_ok=True)
    old = {}
    events = []
    if os.path.exists(DATA):
        prev = json.load(open(DATA, encoding="utf-8"))
        old = {a["id"]: a for a in prev.get("accounts", [])}
        events = prev.get("events", [])
    now = datetime.now(KST).isoformat(timespec="seconds")
    accounts, changed = [], []
    for rid, person in ACCOUNTS:
        try:
            a = fetch(rid)
        except Exception as e:
            a = dict(old.get(rid, {"rank": None, "wins": 0, "losses": 0, "lp": [], "champs": [], "matches": []}))
            a["error"] = str(e)
        else:
            a.pop("error", None)
        a["id"], a["name"], a["tag"], a["person"] = rid, rid.split("#")[0], rid.split("#")[1], person
        if rid in old and "error" not in a and old[rid].get("rank") and key(a) != key(old[rid]):
            o = old[rid]
            changed.append(rid)
            ev = {"t": now, "id": rid,
                  "from": {"rankText": o.get("rankText"), "score": (o.get("rank") or {}).get("score"), "wins": o.get("wins"), "losses": o.get("losses")},
                  "to": {"rankText": a.get("rankText"), "score": (a.get("rank") or {}).get("score"), "wins": a.get("wins"), "losses": a.get("losses")}}
            events.insert(0, ev)
        accounts.append(a)
        time.sleep(1)
    out = {"sect": SECT, "checkedAt": now, "changedLastCheck": changed, "accounts": accounts, "events": events[:100]}
    json.dump(out, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    for a in accounts:
        mark = "*" if a["id"] in changed else " "
        solo = [m for m in a.get("matches", []) if m.get("q") == "SOLORANKED"]
        form = "".join("W" if m["r"] == "WIN" else "L" for m in solo)
        print(f"{mark} {a['id']} ({a['person'] or '-'}) | {a.get('rankText')} | {a.get('wins')}승 {a.get('losses')}패 | 최근솔랭 {form or '-'} | LP기록 {len(a.get('lp', []))}개 | 챔프 {len(a.get('champs', []))}"
              + (f" | 조회실패: {a['error']}" if a.get("error") else ""))
    for ev in events[:len(changed)]:
        print(f"    {ev['id']}: {ev['from']['rankText']} ({ev['from']['wins']}승 {ev['from']['losses']}패) -> {ev['to']['rankText']} ({ev['to']['wins']}승 {ev['to']['losses']}패)")
    print(("CHANGED: " + ", ".join(changed)) if changed else "NO_CHANGE")


main()
