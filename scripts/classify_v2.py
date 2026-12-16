# -*- coding: utf-8 -*-
"""可重現語氣分類 v2（rule-v2）。只反映帖文語氣，唔係預測、唔係買賣建議。

做法：
1. 清理：解 HTML 實體（&amp;）、拎走連結。
2. 推廣帖（using my link 等）直接中性。
3. 逐條規則對全文，命中就計 1 分（同一條規則命中幾次都只計 1）。
4. 偏多分 > 偏空分 → 偏多；偏空分 > 偏多分 → 偏空；否則中性。
5. 修正：否定／反問「go to zero」當偏多；「worst is (almost) over」唔當偏空。
唔再用單獨嘅 fear、long、top、hold、buy、sell、short、lower、higher，因為會誤傷
（例如 long term、top 10、Fear & Greed 指數名）。
"""
import re, html

BULL = [
    ("bullish", r"\bbullish\b"),
    ("bull market/run", r"\bbull (market|run)\b"),
    ("buy the dip", r"\b(buy|buying|bought) the dip\b"),
    ("buying", r"\b(is|are|been|keep|keeps|still) buying\b|\bbuying (now|here|the fear|non[- ]stop)\b|\bwhales? (have |has )?bought\b"),
    ("accumulate", r"\baccumulat(e|es|ed|ing|ion)\b"),
    ("bottom", r"\b(bottom is in|bottomed|bottoming|the bottom|market bottom|cycle bottom|bear market bottoms?|major bottom|local bottom|near (bitcoin )?bottoms?|bitcoin bottoms?)\b"),
    ("on sale / discount", r"\b(on sale|undervalued|\d+(\.\d+)?% discount|generational (buy|opportunity))\b"),
    ("upside target", r"\b(will|going to|gonna|could|can) (hit|reach|see|go to|rally to) \$?\d[\d,.]*\s*(k|m)?\b"),
    ("want price", r"\ball i want .{0,30}\$\d"),
    ("new high / ATH", r"\b(new all[- ]time highs?|new highs?)\b|\b(bitcoin|btc|\$btc)\b.{0,30}\b(hits?|reached|made) (a )?new ath\b"),
    ("breakout", r"\b(breakout|breaks? out|broke out|breaking out)\b"),
    ("back above", r"\b(back|reclaimed|reclaims) above \$?\d"),
    ("broke above", r"\b(broke|breaks) above \$?\d"),
    ("broke $price (向上)", r"\b(broke|breaks) \$\d[\d,.]*k?\b"),
    ("bounce", r"\b(bounce[ds]?|bouncing)\b"),
    ("rally / rebound / recovery / comeback", r"\b(rally|rallies|rebound|rebounds|rebounding|comeback)\b|\babout to make a huge comeback\b"),
    ("mega pump", r"\b(mega|massive|huge) pump\b|\bpump is here\b"),
    ("won't go to zero", r"\b(won'?t|will not|never|not going to|isn'?t going to) go(ing)? to (zero|0)\b"),
    ("worst is over", r"\bworst is (almost )?(over|behind)\b"),
    ("send higher", r"\bsend (bitcoin|btc|it) higher\b"),
    ("short squeeze", r"\bshort squeeze\b"),
    ("upside", r"\bupside\b"),
    ("ETF inflows", r"\b(net inflows?|biggest daily inflows?)\b"),
    ("will bottom / generational bottom", r"\bwill bottom\b|\bgenerational (buying opportunity|bottom)\b|\bturn higher\b"),
    ("buying here", r"\bi'?m buying\b|\bbuying opportunity\b"),
    ("head back toward price", r"\b(head|heads|heading|go|going|move) back (up )?(toward|towards|to) \$?\d"),
    ("pump back", r"\bpump(ing)? back\b"),
    ("parabolic", r"\bparabolic\b"),
    ("best days ahead", r"\bbest days .{0,30}(ahead|to come|coming)\b"),
    ("massive recovery", r"\b(massive|strong|huge) recovery\b"),
    ("中文偏多", r"(看多|牛市|抄底|突破|反彈|反弹|新高|底部)"),
]
BEAR = [
    ("bearish", r"\bbearish\b"),
    ("bear market", r"\bbear market\b(?! bottom)"),
    ("worst period", r"\b(worst|second[- ]worst|third[- ]worst) (q[1-4]|quarter|day|week|month|year|start|performance)\b"),
    ("worst in history", r"\bworst .{0,25}(in|since) .{0,20}(history|years?|ftx|covid)\b"),
    ("bloodbath", r"\b(bloodbath|blood bath|massacre|carnage)\b"),
    ("crypto crash", r"\b(bitcoin|btc|\$btc|crypto|eth|market|altcoins?) (has |have |is |are |can |could |will |likely to |to )?(just )?crash(es|ed|ing)?\b|\bcrashed -?\$?\d"),
    ("dump", r"\b(dump(s|ed|ing)?)\b"),
    ("capitulation", r"\bcapitulat(e|ed|ion|ing)\b"),
    ("fell / dropped below", r"\b(fell|falls|fall|dropped|drops|drop|broke|breaks|slipped|slips|crashed|plunged|dipped|sinks|sank) (below|under) \$?\d"),
    ("new low", r"\b(new (cycle |yearly |year )?lows?|cycle low|lower lows?|multi[- ]year low)\b"),
    ("lowest since", r"\b(bitcoin|btc|\$btc|crypto|eth)\b.{0,40}\blowest (level |price )?(since|ever|in \d)"),
    ("plunge / tank", r"\b(bitcoin|btc|\$btc|crypto|market)\b.{0,30}\b(plung(e|es|ed|ing)|tank(s|ed|ing)?|tumbl(e|es|ed|ing)|nosedive|freefall)\b"),
    ("sell-off", r"\b(sell[- ]?offs?|selloff|heavy selling|heaviest selling|panic selling)\b"),
    ("collapsed below", r"\bcollapsed below\b"),
    ("downside", r"\bdownside\b"),
    ("liquidations", r"\bliquidat(ed|ions)\b"),
    ("ETF outflows", r"\b(net outflows?|etf outflows?|days? of .{0,20}outflows?)\b"),
    ("rekt", r"\b(rekt|portfoliogone)\b"),
    ("going to zero", r"\b(going|headed|heading|go) to (zero|0)\b"),
    ("support lost", r"\b(running out of support|low lost|support lost|lost support)\b"),
    ("another low", r"\banother low\b"),
    ("crypto down %", r"\b(bitcoin|btc|\$btc|crypto|eth)\b.{0,20}\b(is |are )?down -?\d+(\.\d+)?%"),
    ("中文偏空", r"(看空|熊市|崩盤|崩盘|暴跌|下跌|跳水)"),
]

bull_c = [(n, re.compile(p, re.I)) for n, p in BULL]
bear_c = [(n, re.compile(p, re.I)) for n, p in BEAR]

NEG_ZERO = re.compile(r"\b(won'?t|will not|never|not going to|isn'?t going to) go(ing)? to (zero|0)\b", re.I)
RHET_ZERO = re.compile(r"\b(done acting like|stop saying|who (still )?thinks).{0,40}(zero|0)\b", re.I)
WORST_OVER = re.compile(r"\bworst is (almost )?(over|behind)\b", re.I)
PROMO = re.compile(r"(using my link|use my link|referral code|paid partnership)", re.I)

def normalize(text):
    t = html.unescape(text or "")
    t = re.sub(r"https?://\S+", " ", t)
    return t.replace("’", "'").replace("‘", "'")

def classify_detail(text):
    t = normalize(text)
    if PROMO.search(t):
        return "neutral", [], ["promo"]
    b = [n for n, r in bull_c if r.search(t)]
    e = [n for n, r in bear_c if r.search(t)]
    if NEG_ZERO.search(t) or RHET_ZERO.search(t):
        if "going to zero" in e:
            e.remove("going to zero")
        if RHET_ZERO.search(t) and "won't go to zero" not in b:
            b.append("won't go to zero")
    if WORST_OVER.search(t):
        e = [x for x in e if not x.startswith("worst")]
    if len(b) > len(e):
        return "bullish", b, e
    if len(e) > len(b):
        return "bearish", b, e
    return "neutral", b, e

def classify(text):
    return classify_detail(text)[0]
