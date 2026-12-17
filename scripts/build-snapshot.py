#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, re, hashlib
from datetime import datetime, timezone, timedelta
from pathlib import Path
from html import unescape
import sys
sys.path.insert(0, str(Path("/workspace/kol-sentiment/scripts")))
from classify import classify as classify_v3, classify_detail
from classify_v2 import classify as classify_v2_label
from extract_levels import extract_all as extract_price_levels

ROOT = Path("/workspace/kol-sentiment")
DATA = ROOT / "data"
NOW = datetime.now(timezone.utc)
TZ8 = timezone(timedelta(hours=8))

KOL_HANDLES = [
    # core original 10
    "saylor", "100trillionUSD", "AshCrypto", "LLuciano_BTC", "MMCrypto",
    "cryptorover", "carlmoon", "danheld", "CryptoCapo_", "CryptoHayes",
    # expansion merged into same mixed pool (reviewed 2026-12-17)
    "elliotrades", "CryptoMichNL", "davidgokhshtein", "DonAlt", "CryptoTony__",
    "rektcapital", "Trader_XO", "TechDev_52", "ki_young_ju", "MerlijnTrader",
    "cburniske", "TedPillows", "Anbessa100", "TheBTCTherapist", "TheRealPlanC",
    "jasonpizzino", "CryptoJelleNL", "blknoiz06", "KoroushAK", "IvanOnTech",
    # second expansion merged into same mixed pool (reviewed 2026-12-17, content still market views)
    "EmperorBTC", "DaanCrypto", "Nebraskangooner", "KillaXBT", "therationalroot",
    "CryptoBullet1", "Crypto_Ed_NL", "CrypNuevo", "TraderMercury", "Crypto_Scient",
    "sminston_with",
    # third expansion merged into same mixed pool (user-provided references, added 2026-12-17)
    "Bitebishuqin", "crypto_punkX", "CryptoFenggebtc",
]
CORE_HANDLES = KOL_HANDLES[:10]
EXPANSION_HANDLES = KOL_HANDLES[10:30]
SECOND_EXPANSION_HANDLES = KOL_HANDLES[30:41]
THIRD_EXPANSION_HANDLES = KOL_HANDLES[41:]
JOINED_AT_THIRD = "2026-12-17T11:00:00+08:00"
JOINED_AT_SECOND = "2026-12-17T08:00:00+08:00"
JOINED_AT_CORE = "2026-12-16T00:00:00+08:00"
JOINED_AT_EXPANSION = "2026-12-17T00:00:00+08:00"
JOINED_AT = JOINED_AT_CORE  # fallback

BULL = [
    r"\bbullish\b", r"\bbull\b", r"\bbuy\b", r"\bbuying\b", r"\baccumulate\b", r"\baccumulation\b",
    r"\bbottom\b", r"\bbottoms?\b", r"\bundervalued\b", r"\bon sale\b", r"\bcheap\b", r"\bdiscount\b",
    r"\bbreakout\b", r"\brally\b", r"\bupside\b", r"\bhigher\b", r"\bath\b", r"\bmoon\b",
    r"\blong\b", r"\blongs\b", r"\bsqueeze\b", r"\brecovery\b", r"\brebound\b", r"\bhold\b",
    r"\bhodl\b", r"\bopportunity\b", r"\bsupercycle\b", r"never sell", r"buy the dip", r"buying dip",
    r"看多", r"底部", r"牛市", r"抄底", r"蓄勢", r"蓄势", r"上漲", r"上涨", r"突破",
]
BEAR = [
    r"\bbearish\b", r"\bbear\b", r"\bsell\b", r"\bselling\b", r"\bdump\b", r"\bcrash\b",
    r"\btop\b", r"\btops?\b", r"\bovervalued\b", r"\bdownside\b", r"\bshort\b", r"\bshorts\b",
    r"\bcollapse\b", r"\bfear\b", r"\bcapitulation\b", r"\brecession\b", r"\bbubble\b",
    r"\bliquidation\b", r"\bbleed\b", r"\blower\b", r"\bdanger\b", r"dead cat",
    r"看空", r"頂部", r"顶部", r"熊市", r"崩盤", r"崩盘", r"下跌", r"砸盤", r"砸盘",
]

bull_re = re.compile("|".join(BULL), re.I)
bear_re = re.compile("|".join(BEAR), re.I)

def classify(text: str) -> str:
    t = text or ""
    b = len(bull_re.findall(t))
    e = len(bear_re.findall(t))
    if b == 0 and e == 0:
        return "neutral"
    if b > e:
        return "bullish"
    if e > b:
        return "bearish"
    return "neutral"

def parse_iso(s):
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except Exception:
        return None

raw = json.loads((DATA / "posts-raw.json").read_text())
users_raw = json.loads((DATA / "users-raw.json").read_text())
user_meta = {u["username"]: u for u in users_raw.get("data") or []}

# Roster — all 44 in same mixed pool (core list drives ratios); expansion mirrors the 20 for schema
roster = []
expansion = []
for h in KOL_HANDLES:
    u = user_meta.get(h) or {}
    is_exp = h in EXPANSION_HANDLES
    entry = {
        "username": h,
        "name": u.get("name") or h,
        "id": u.get("id"),
        "followers": (u.get("public_metrics") or {}).get("followers_count"),
        "avatar": u.get("profile_image_url"),
        "joinedAt": JOINED_AT_THIRD if h in THIRD_EXPANSION_HANDLES else JOINED_AT_SECOND if h in SECOND_EXPANSION_HANDLES else (JOINED_AT_EXPANSION if is_exp else JOINED_AT_CORE),
        "reviewed": True,
        "reviewedNote": (
            "2026-12-17 用戶提供參考帳號，加入混合池"
            if h in THIRD_EXPANSION_HANDLES else
            "2026-12-17 審查：內容仍然貼大市，加入混合池"
            if h in SECOND_EXPANSION_HANDLES else
            "2026-12-17 審核後加入混合池（質素優先；SatoshiFlipper/DylanLeClair 已換走）"
            if is_exp else
            "2026-12-16 抽近期原創帖，確認有講大市睇法"
        ),
        "pool": "expansion" if is_exp else "core",
    }
    # UI counts roster.core length → keep all 44 in core for mixed-pool display
    roster.append({**entry, "pool": "core"})
    if is_exp:
        expansion.append(entry)

# Posts for KOL pool only
kol_posts = []
for p in raw.get("posts") or []:
    if p.get("username") not in KOL_HANDLES:
        continue
    sent = classify_v3(p.get("text") or "")
    _s, _b, _e = classify_detail(p.get("text") or "")
    created = parse_iso(p.get("created_at"))
    kol_posts.append({
        **p,
        "sentiment": sent,
        "sentimentPrev": classify_v2_label(p.get("text") or ""),
        "ruleHits": {"bull": _b, "bear": _e},
        "created_ms": int(created.timestamp() * 1000) if created else None,
    })

# BigTechAlert separate
bta_posts = []
for p in raw.get("posts") or []:
    if p.get("username") != "BigTechAlert":
        continue
    created = parse_iso(p.get("created_at"))
    bta_posts.append({
        "id": p["id"],
        "username": "BigTechAlert",
        "created_at": p.get("created_at"),
        "created_ms": int(created.timestamp() * 1000) if created else None,
        "text": p.get("text") or "",
        "url": p.get("url"),
    })
bta_posts.sort(key=lambda x: x.get("created_ms") or 0, reverse=True)

def window_stats(posts, hours):
    cutoff = NOW.timestamp() * 1000 - hours * 3600 * 1000
    subset = [p for p in posts if (p.get("created_ms") or 0) >= cutoff]
    counts = {"bullish": 0, "bearish": 0, "neutral": 0}
    for p in subset:
        counts[p["sentiment"]] = counts.get(p["sentiment"], 0) + 1
    total = sum(counts.values())
    def pct(n):
        return round(100.0 * n / total, 1) if total else 0.0
    return {
        "hours": hours,
        "total": total,
        "bullish": counts["bullish"],
        "bearish": counts["bearish"],
        "neutral": counts["neutral"],
        "bullishPct": pct(counts["bullish"]),
        "bearishPct": pct(counts["bearish"]),
        "neutralPct": pct(counts["neutral"]),
    }

windows = {
    "24h": window_stats(kol_posts, 24),
    "7d": window_stats(kol_posts, 24 * 7),
    "14d": window_stats(kol_posts, 24 * 14),
}

# Coverage
cov_map = {c["username"]: c for c in raw.get("coverage") or []}
coverage_accounts = []
complete_n = 0
for h in KOL_HANDLES:
    c = cov_map.get(h) or {}
    ok = bool(c.get("complete14d"))
    if ok:
        complete_n += 1
    coverage_accounts.append({
        "username": h,
        "count": c.get("count") or 0,
        "oldestAgeDays": c.get("oldestAgeDays"),
        "complete14d": ok,
        "hasMore": c.get("hasMore"),
        "oldest": c.get("oldest"),
        "newest": c.get("newest"),
    })

# Parse BlockBeats markdown
bb_md = (DATA / "bb-web.md").read_text(encoding="utf-8", errors="replace") if (DATA / "bb-web.md").exists() else ""
bb_items = []
# Pattern: time line, then title, then body until [原文链接] or next time
parts = re.split(r"\n(?=\s*\d{1,2}:\d{2}\s*\n)", bb_md)
for part in parts:
    part = part.strip()
    if not part:
        continue
    m = re.match(r"(\d{1,2}:\d{2})\s*\n(.+?)(?:\n|$)", part)
    if not m:
        continue
    time_s, title = m.group(1), m.group(2).strip()
    if title.startswith("Page image") or title.startswith("BlockBeats"):
        continue
    body = part[m.end():].strip()
    body = re.sub(r"\[原文链接\]|\(https://image\.[^)]+\)", "", body).strip()
    # Try find flash link in original - markdown may not have it; leave source page
    source_url = "https://www.theblockbeats.info/newsflash"
    # Match related KOL posts by keyword overlap
    related = []
    key = re.findall(r"[A-Za-z]{3,}|\u4e00-\u9fff{2,}", title)
    # simpler: search title tokens in posts
    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9]{4,}", title)][:6]
    if tokens:
        for p in kol_posts:
            text_l = (p.get("text") or "").lower()
            hits = sum(1 for t in tokens if t.lower() in text_l)
            if hits >= 2:
                related.append({"username": p["username"], "url": p["url"], "id": p["id"]})
                if len(related) >= 3:
                    break
    bb_items.append({
        "source": "BlockBeats",
        "time": time_s,
        "title": title,
        "summary": body[:280],
        "url": source_url,
        "relatedX": [],
    })

bb_status = {
    "ok": len(bb_items) > 0,
    "count": len(bb_items),
    "error": None if bb_items else "BlockBeats 快訊解析唔到內容",
    "fetchedAt": NOW.isoformat(),
    "sourceUrl": "https://www.theblockbeats.info/newsflash",
}

# PANews 快訊：用 RSS type=NEWS。已抽 20 條 RSS 項目打開文章頁，頁面資料 type 全部係 NEWS；
# PANews 文章頁側欄「PANews 快訊」列出嘅項目 type 亦係 NEWS，長文係 NORMAL。
# 快訊頁本身 SSR 仍然載唔到 articles:newsflash，所以改用呢個 RSS。
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
pn_items = []
pn_error = None
rss_path = DATA / "pn-rss-fresh.xml"
try:
    root = ET.parse(rss_path).getroot()
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        desc = (it.findtext("description") or "").strip()
        pub = it.findtext("pubDate")
        if not title or "/articles/" not in link:
            continue
        try:
            dt = parsedate_to_datetime(pub).astimezone(TZ8)
            tstr = dt.strftime("%m-%d %H:%M")
        except Exception:
            tstr = ""
        related = []
        tokens = [w.lower() for w in re.findall(r"[A-Za-z0-9]{4,}", title)][:6]
        if tokens:
            for p in kol_posts:
                tl = (p.get("text") or "").lower()
                if sum(1 for w in tokens if w in tl) >= 2:
                    related.append({"username": p["username"], "url": p["url"], "id": p["id"]})
                    if len(related) >= 3:
                        break
        pn_items.append({
            "source": "PANews",
            "time": tstr,
            "title": title,
            "summary": desc[:280],
            "url": link,
            "relatedX": [],
        })
        if len(pn_items) >= 15:
            break
except Exception as ex:
    pn_error = f"PANews RSS 讀取失敗：{ex}"
pn_status = {
    "ok": len(pn_items) > 0,
    "count": len(pn_items),
    "error": None if pn_items else (pn_error or "PANews 快訊載入失敗"),
    "fetchedAt": NOW.isoformat(),
    "sourceUrl": "https://www.panewslab.com/zh/newsflash",
    "via": "https://www.panewslab.com/rss.xml?lang=zh&type=NEWS",
    "verified": "抽 20/100 條 RSS 項目，文章頁 type 全部係 NEWS（PANews 快訊類型）",
}

# Sort posts newest first for display
kol_posts_sorted = sorted(kol_posts, key=lambda x: x.get("created_ms") or 0, reverse=True)

rule_zh = (
    "分類規則 rule-v6（可重現、唔係預測）：以 rule-v2 偏多／偏空短語規則做底，每條規則最多計 1 分。"
    "再加修正：推廣帖中性；只講股票、黃金、白銀、石油等其他資產而冇提 BTC／crypto 嘅帖中性；"
    "死亡交叉本身唔當偏空，帖文明講上次之後大升先當偏多；空頭爆倉唔當偏空；"
    "「bottom」只出現喺問句而作者冇表態，唔計偏多；「stop panic selling」唔當偏空；「not turning bearish」唔當偏空；"
    "反諷（例如叫咗 rally 但結果係 clearance sale）按實際語氣；圖片帖文字冇方向就保持中性，唔估圖。"
    "補充短語例如 still early、next leg up、going higher、green weekly close、dropped below the rainbow chart。"
    "偏多分多過偏空分→偏多，相反→偏空，同分或冇命中→中性。"
    "v4 再處理：否定（not turning bearish）、條件句跌穿、叫人唔好恐慌賣、反駁歸零恐慌、底部接近／底部訊號、rally 問句、描述他人空倉、週期買賣講法、熊市完結。v5 再處理：崩跌講成機會、長期入場機會、最差就快過去、底部歷史描述加問句、bullish 講創新或監管、Fear & Greed 同歷史 bottom 比較、What if 假設問句、ETF 流出但期待買盤回歸、市佔率帖、只講 SpaceX 等其他資產、作者講熊市就快完、交易社群推廣、交易更新講利潤、作者唔認同恐慌賣。只反映帖文語氣，唔係倉位，亦唔係買賣建議。"
)

snapshot = {
    "version": "0.1.6",
    "title": "豬髀 KOL 情緒",
    "generatedAt": NOW.isoformat(),
    "generatedAtLocal": NOW.astimezone(TZ8).strftime("%Y-%m-%d %H:%M:%S Asia/Shanghai"),
    "disclaimer": "情緒只係帖文語氣，唔係倉位，亦唔係買賣建議。",
    "rule": rule_zh,
    "xCalls": raw.get("xCalls"),
    "xCallsBackfill": raw.get("xCallsBackfill"),
    "ruleVersion": "rule-v6",
    "roster": {
        "core": roster,
        "expansion": expansion,
        "note": "混合池 44 人（原本 10 + 2026-12-17 擴充 20 + 2026-12-17 再擴充 11 + 2026-12-17 再加 3）。之後新 KOL 仍要先審查近期帖文，確認有質素、會講大市，先加入同一個混合池。唔收 SatoshiFlipper / DylanLeClair / Eljaboom。",
    },
    "coverage": {
        "accountsTotal": len(KOL_HANDLES),
        "accountsComplete14d": complete_n,
        "accountsFetched": sum(1 for c in coverage_accounts if c["count"] > 0),
        "accounts": coverage_accounts,
        "incompleteNote": "齊 = 已讀到近 14 日起點，或者 API 冇下一頁。未齊就標未齊，唔假裝齊。",
    },
    "windows": windows,
    "posts": kol_posts_sorted,
    "news": {
        "blockbeats": {"status": bb_status, "items": bb_items[:20]},
        "panews": {"status": pn_status, "items": pn_items},
    },
    "priceLevels": extract_price_levels(kol_posts_sorted),
    "bigTechAlert": {
        "username": "BigTechAlert",
        "url": "https://x.com/BigTechAlert",
        "note": "獨立一欄，唔混入 BTC 情緒。",
        "coverage": cov_map.get("BigTechAlert"),
        "posts": bta_posts[:30],
    },
}

latest_path = DATA / "latest.json"
latest_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

# Also write a tiny meta for cache-bust awareness
(DATA / "meta.json").write_text(json.dumps({
    "version": "0.1.6",
    "generatedAt": snapshot["generatedAt"],
    "path": "data/latest.json",
}, ensure_ascii=False, indent=2), encoding="utf-8")

print("wrote", latest_path, "posts", len(kol_posts_sorted), "bb", len(bb_items))
pl = snapshot["priceLevels"]["stats"]
print("priceLevels", pl["markCount"], "marks across", pl["postCount"], "posts", pl["byRole"])
print("windows", json.dumps(windows, ensure_ascii=False))
print("coverage", complete_n, "/", len(KOL_HANDLES))
for c in coverage_accounts:
    print(f"  @{c['username']}: {c['count']} posts, {c['oldestAgeDays']}d, complete={c['complete14d']}")
