# -*- coding: utf-8 -*-
"""可重現語氣分類 v3（rule-v3）。只反映帖文語氣，唔係預測、唔係買賣建議。

流程：
1. 以 rule-v2 短語規則做底（見 classify_v2.py）。
2. 推廣帖 → 中性。
3. 只講其他資產（股票、黃金、白銀、石油、個別股票、其他國家貨幣），冇提 BTC／crypto／ETH／山寨 → 中性。
4. 死亡交叉（death cross）：本身唔當偏空。如果帖文明講上次之後大升／牛市 → 偏多；冇講方向 → 中性。
5. 爆倉：只講空頭爆倉（shorts liquidated）唔當偏空；多頭爆倉先當偏空。
6. 「bottom」出現喺問句（Is the bottom in?）而作者冇表態 → 唔計偏多。
7. 補充明顯方向短語：still early、next leg up、going higher、green weekly close、dropped below the rainbow chart 等。
8. 圖片帖：文字冇方向就保持中性，唔估圖。
"""
import re
import classify_v2 as v2

CRYPTO = re.compile(r"(bitcoin|\bbtc\b|\$btc|#btc|crypto|\beth\b|\$eth|ethereum|altcoin|\bsol\b|\$sol|\bxrp\b|\$xrp)", re.I)
OTHER_ASSET = re.compile(
    r"(stock market|stocks?\b|nasdaq|s&p|dow\b|nikkei|kospi|korean stock|japanese stock|indian stock|"
    r"\bgold\b|silver|precious metals|\boil\b|peso|nvidia|tesla|apple shares|tech stocks|\bai stocks)",
    re.I,
)
PROMO = v2.PROMO

DEATH = re.compile(r"death cross", re.I)
DEATH_BULL_AFTER = re.compile(r"(last time|previous|prior).{0,80}(pump\w*|rall\w*|surg\w*|rose|up \d|bull market|\d+% )", re.I | re.S)

SHORT_LIQ = re.compile(r"shorts? (got |were |was )?liquidat|liquidat\w* (of )?shorts|short squeeze", re.I)
LONG_LIQ = re.compile(r"longs? (got |were |was )?liquidat|liquidat\w* (of )?longs", re.I)

BOTTOM_Q = re.compile(r"\b(is|are|was|has|have)\b[^?.!]{0,40}\bbottom\b[^?.!]{0,20}\?", re.I)

EXTRA_BULL = [
    ("still early", r"^\s*(we are|we're|you are|you're|it's|its)?\s*still early\b"),
    ("next leg up", r"\bnext leg up\b|\bleg up\b"),
    ("going higher", r"\b(going|headed|heading) higher\b|\bgo(ing)? higher\b"),
    ("green weekly close", r"\bgreen weekly close\b|\bfirst green week\b"),
    ("playing out nicely", r"\bplaying out beautifully\b"),
    ("future bright", r"\bfuture (looks|is) bright\b|\blong[- ]term future is good\b"),
    ("survived / not give up", r"\bnot the time to give up\b"),
    ("become rich", r"\bbecome rich\b"),
    ("relief rally", r"\brelief rally\b"),
]
EXTRA_BEAR = [
    ("below rainbow chart", r"\b(dropped|fell|falls|crashed) (completely )?below the rainbow\b|\bbelow the rainbow chart\b"),
    ("breakdown", r"\bbreakdown\b"),
    ("we are cooked", r"\bwe are cooked\b|\bwe're cooked\b"),
    ("targets getting lower", r"\btargets are getting lower\b"),
    ("this is bad", r"\bthis is bad\b"),
]
extra_bull = [(n, re.compile(p, re.I)) for n, p in EXTRA_BULL]
extra_bear = [(n, re.compile(p, re.I)) for n, p in EXTRA_BEAR]


def classify_detail(text):
    t = v2.normalize(text)
    notes = []
    if PROMO.search(t):
        return "neutral", [], ["promo"]

    label, b, e = v2.classify_detail(text)
    b, e = list(b), list(e)

    for n, r in extra_bull:
        if r.search(t) and n not in b:
            b.append(n)
    for n, r in extra_bear:
        if r.search(t) and n not in e:
            e.append(n)

    # 死亡交叉本身唔當偏空
    if DEATH.search(t):
        if DEATH_BULL_AFTER.search(t):
            if "death cross 後曾大升" not in b:
                b.append("death cross 後曾大升")
            notes.append("death cross 但帖文講上次之後大升")
        else:
            notes.append("death cross 冇講方向")
            # 唔加偏空；如果冇其他方向就中性

    if "below rainbow chart" in e and re.search(r"(every time|last two times|afterwards|historically).{0,120}rall", t, re.I | re.S):
        e.remove("below rainbow chart")
        notes.append("跌穿彩虹圖但講之後大反彈")

    # 空頭爆倉唔當偏空
    if "liquidations" in e and SHORT_LIQ.search(t) and not LONG_LIQ.search(t):
        e.remove("liquidations")
        if "shorts liquidated" not in b:
            b.append("shorts liquidated")
        notes.append("空頭爆倉")

    # 問句入面嘅 bottom，作者冇表態
    bottom_question = "bottom" in b and bool(BOTTOM_Q.search(t)) and len(b) == 1
    if bottom_question:
        b.remove("bottom")
        notes.append("bottom 只係問句")

    # 反諷：叫咗 rally 但結果係 clearance sale / brutal
    if re.search(r"more like brutal|christmas clearance sale", t, re.I):
        b = [x for x in b if x != "rally / rebound / recovery / comeback"]
        if "反諷：期待落空" not in e:
            e.append("反諷：期待落空")
        notes.append("反諷")

    # 「struggling to break out」唔係突破
    if "breakout" in b and re.search(r"struggl\w* to break ?out|fail\w* to break ?out|rejected", t, re.I):
        b.remove("breakout")
        notes.append("未成功突破")

    # 「stop / don't panic selling」係叫人唔好恐慌，唔當偏空
    if re.search(r"\b(stop|don'?t|do not|never) panic sell", t, re.I):
        e = [x for x in e if x not in ("sell-off",)]
        notes.append("叫人唔好恐慌賣")

    # 「not turning bearish」係否定
    if "bearish" in e and re.search(r"\bnot (turning|being)? ?bearish\b", t, re.I):
        e.remove("bearish")
        notes.append("否定 bearish")

    # 比特幣市佔率跌穿唔等於 BTC 價跌
    if "fell / dropped below" in e and re.search(r"dominance (just )?(dropped|fell|falls) below", t, re.I) and not re.search(r"(bitcoin|btc|\$btc) (just )?(dropped|fell|falls) below \$", t, re.I):
        e.remove("fell / dropped below")
        notes.append("dominance 跌穿")

    # 只講其他資產
    if OTHER_ASSET.search(t) and not CRYPTO.search(t):
        return "neutral", b, e + ["只講其他資產"]

    if bottom_question and len(e) > len(b):
        return "neutral", b, e + ["bottom 問句，唔因其他字轉偏空"]
    if len(b) > len(e):
        return "bullish", b, e
    if len(e) > len(b):
        return "bearish", b, e
    return "neutral", b, e


def classify(text):
    return classify_detail(text)[0]
