# -*- coding: utf-8 -*-
"""可重現語氣分類 v5（rule-v5）。只反映帖文語氣，唔係預測、唔係買賣建議。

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
    r"\bgold\b|silver|precious metals|\boil\b|peso|nvidia|tesla|spacex|apple shares|tech stocks|\bai stocks)",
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

    # v4：否定、反駁恐慌、叫人唔好賣、問句、描述他人空倉
    # 條件句「if ... breaks below」只係假設，唔係作者睇跌
    if "fell / dropped below" in e and re.search(r"\bif\b[^.]{0,40}\b(breaks?|dips?|drops?|falls?) below", t, re.I) \
            and not re.search(r"\b(just|now) (broke|dipped|dropped|fell) below", t, re.I):
        e.remove("fell / dropped below")
        notes.append("條件句跌穿")

    # 作者講唔會轉熊／準備限價買
    if re.search(r"\bnot turning bearish\b|\blimit buys?\b", t, re.I):
        e = []
        if re.search(r"\blimit buys?\b", t, re.I) and "limit buys" not in b:
            b.append("limit buys")
        notes.append("作者唔轉熊／限價買")

    # 叫人唔好恐慌賣：作者立場係叫人頂住，唔當偏空
    if re.search(r"\b(stop|don'?t|do not|never) panic sell", t, re.I):
        e = []
        notes.append("叫人唔好恐慌賣，唔當偏空")

    # 反駁歸零恐慌
    zero_rebut = re.search(
        r"(everyone (thinks|is convinced)|makes you feel like|feel like it'?s).{0,40}going to zero", t, re.I | re.S
    ) and re.search(r"(don'?t underestimate|proved them wrong|don'?t lose perspective|it can evolve|never designed)", t, re.I)
    if zero_rebut and "going to zero" in e:
        e.remove("going to zero")
        if "反駁歸零恐慌" not in b:
            b.append("反駁歸零恐慌")
        notes.append("反駁歸零恐慌")

    # 底部接近
    if re.search(r"\bbottom (might|may|could) be (closer|near|in)\b|\bbottom is (closer|near)\b", t, re.I):
        e = [x for x in e if x not in ("sell-off", "crypto crash")]
        if "底部接近" not in b:
            b.append("底部接近")
        notes.append("作者傾向底部接近")

    # 描述他人空倉，問句冇作者睇多
    if "bullish" in b and re.search(r"\bflip bullish\s*\?|\bwhen does .{0,40}bullish\s*\?", t, re.I):
        b.remove("bullish")
        notes.append("問他人幾時轉多")
    if re.search(r"\bnet short exposure\b|\bshorts?: \$", t, re.I) and re.search(r"\?", t):
        b = [x for x in b if x not in ("bullish",)]
        notes.append("描述他人空倉")

    # 問句：Is the relief rally here? 作者冇表態
    if re.search(r"\bis the (relief )?rally here\s*\?", t, re.I):
        b = [x for x in b if x not in ("rally / rebound / recovery / comeback", "relief rally")]
        notes.append("rally 只係問句")

    # 週期買賣講法，唔係作者睇跌
    if re.search(r"buy \$btc 500 days before the halving", t, re.I):
        e = [x for x in e if x != "crypto crash"]
        notes.append("週期買賣講法")

    # 「end of the bear market」係講熊市完，唔當偏空
    if "bear market" in e and re.search(r"\bend of (bitcoin'?s |the |this )?bear market\b|\bbear market (is )?(over|ending)\b", t, re.I):
        e.remove("bear market")
        if "熊市完結" not in b:
            b.append("熊市完結")
        notes.append("講熊市完結")

    # 「Bottom sign!」係作者講底部訊號
    if re.search(r"\bbottom sign\b|\bbottom signal\b", t, re.I):
        if "bottom sign" not in b:
            b.append("bottom sign")
        # 爆倉喺呢度係作者用嚟講見底，唔當偏空
        e = [x for x in e if x != "liquidations"]
        notes.append("底部訊號")

    # 問句「Will we see a ... rally?」作者冇表態
    if re.search(r"\bwill (we|it) (see|be) .{0,30}rally\s*\?", t, re.I) and len(b) <= 2:
        b = [x for x in b if x not in ("rally / rebound / recovery / comeback", "relief rally")]
        notes.append("rally 只係問句")

    # 反問「AND YOU'RE BEARISH?」係質疑睇空，唔當偏空
    if "bearish" in e and re.search(r"\byou'?re bearish\s*\?|\bstill bearish\s*\?", t, re.I):
        e.remove("bearish")
        notes.append("反問 bearish")

    # 回顧歷史「I've held through ... crash」唔係講而家睇跌
    if "crypto crash" in e and re.search(r"(held through|survived).{0,200}crash", t, re.I | re.S) \
            and not re.search(r"\b(is|are) crashing\b|\bjust crashed\b", t, re.I):
        e.remove("crypto crash")
        notes.append("回顧歷史崩跌")

    # v5：崩跌講成機會
    if "crypto crash" in e and re.search(r"\bcrash\w*\b.{0,220}(opportunit|allow \w+ to enter|chance to (buy|enter))", t, re.I | re.S) \
            and not re.search(r"\b(is|are) crashing\b|\bjust crashed\b", t, re.I):
        e.remove("crypto crash")
        if "崩跌講成機會" not in b:
            b.append("崩跌講成機會")
        notes.append("作者將崩跌講成機會")

    # v5：最差一週但結尾講長期入場機會
    if re.search(r"generational (entries|eateries|entry|buying opportunit)", t, re.I):
        e = [x for x in e if not x.startswith("worst")]
        if "長期入場機會" not in b:
            b.append("長期入場機會")
        notes.append("長期入場機會")

    # v5：底部只係歷史描述，後面係問句，作者冇表態
    if "bottom" in b and re.search(r"\bwill this time be different\s*\?", t, re.I):
        b.remove("bottom")
        notes.append("底部只係問句")

    # v5：「bullish for innovation / adoption / regulation」講創新或監管，唔係價格方向
    if "bullish" in b and re.search(r"\bbullish for (crypto |the )?(innovation|adoption|regulation|developers|builders|development)", t, re.I):
        b.remove("bullish")
        notes.append("bullish 講創新／監管")

    # v5：「bear market bottom」只係比較恐慌指數嘅歷史水平
    if "bottom" in b and re.search(r"\bbelow (the )?(levels seen (during|in) )?(the )?(ftx|covid|2022|previous|bear)", t, re.I) \
            and re.search(r"fear (&amp;|&|and) greed", t, re.I) \
            and not re.search(r"\b(bottom (is|might|could|may) (in|near|closer)|near (the )?bottom|bottoming|signal)", t, re.I):
        b.remove("bottom")
        notes.append("bottom 只係比較歷史恐慌水平")

    # v5：「What if ...?」假設問句，作者冇表態
    if re.match(r"\s*what if\b", t, re.I) and re.search(r"\?", t):
        b = []
        notes.append("假設問句")

    # v5：ETF 流出但結尾期待需求回歸帶嚟買盤，方向唔清楚
    if "ETF outflows" in e and re.search(r"\bbut\b.{0,40}\b(imagine|buying pressure)\b.{0,60}\breturns?\b", t, re.I | re.S):
        e.remove("ETF outflows")
        notes.append("流出但期待買盤回歸")

    # v5：市佔率帖入面嘅 capitulation 唔係講 BTC 方向
    if "capitulation" in e and re.search(r"dominance", t, re.I) \
            and not re.search(r"(bitcoin|btc|\$btc|price) (is |has |just )?(crash|dump|plung|collaps)", t, re.I):
        e.remove("capitulation")
        notes.append("市佔率帖嘅 capitulation")
    if "crypto crash" in e and re.search(r"dominance crashed", t, re.I) \
            and not re.search(r"btc/usd|\$btc|price", t, re.I):
        e.remove("crypto crash")
        notes.append("市佔率崩跌")

    # v5：最差一年就快完、之後係綠色年份，作者講最差就快過去
    if re.search(r"\bworst (year|is)\b.{0,40}\b(almost over|nearly behind|behind us)\b|\bworst is nearly behind\b", t, re.I | re.S):
        e = [x for x in e if not x.startswith("worst")]
        if "最差就快過去" not in b:
            b.append("最差就快過去")
        notes.append("最差就快過去")

    # v5：作者講熊市就快完
    if "bear market" in e and re.search(r"\bbear market (is )?(nearing|near) (its |the )?end\b|\bbear market is nearing its end\b", t, re.I):
        e.remove("bear market")
        if "熊市就快完" not in b:
            b.append("熊市就快完")
        notes.append("作者講熊市就快完")

    # v5：交易社群招募帖係推廣
    if re.search(r"\bjoin (our|my) (trading )?community\b", t, re.I):
        return "neutral", b, e + ["推廣：交易社群"]

    # v5：交易更新講自己利潤，爆倉只係交代過程
    if "liquidations" in e and re.search(r"\btrade update\b", t, re.I) and re.search(r"\bprofit\b", t, re.I) \
            and not re.search(r"\b(crash|dump|plunge)\w*", t, re.I):
        e.remove("liquidations")
        notes.append("交易更新講利潤")

    # v5：描述別人恐慌賣，作者話唔理解，唔係作者睇跌
    if "sell-off" in e and re.search(r"panic selling.{0,40}never understand", t, re.I | re.S):
        e.remove("sell-off")
        notes.append("作者唔認同恐慌賣")

    # v6：問句「Can we make this Christmas bullish」唔係作者表態
    if "bullish" in b and re.search(r"\bcan we make\b[^?]{0,40}\bbullish\b[^?]*\?", t, re.I):
        b.remove("bullish")
        notes.append("bullish 只係問句")

    # v6：叫人睇另一個帳戶，係推廣
    if re.search(r"\bcheck this account\b", t, re.I):
        return "neutral", b, e + ["推廣：叫人睇另一個帳戶"]

    # v6：列舉各類資產今年都蝕，唔係講 BTC 方向
    if "rekt" in e and re.search(r"\brekt everyone\b", t, re.I) and re.search(r"cash holders|stock holders", t, re.I):
        e.remove("rekt")
        notes.append("各類資產都蝕，唔係 BTC 方向")

    # v6：問句「Is Bitcoin and Crypto fucked?」後面話 but here is the reality，唔當作者睇跌
    if "sell-off" in e and re.search(r"\bfucked\s*\?", t, re.I) and re.search(r"but here is the reality", t, re.I):
        e.remove("sell-off")
        notes.append("問句後面轉去講現實")

    # v6：問鯨魚「does he think the worst is over?」唔係作者表態
    if "worst is over" in b and re.search(r"\bdoes (he|she|they) think the worst is over\s*\?", t, re.I):
        b.remove("worst is over")
        notes.append("問鯨魚，唔係作者表態")

    # v6：別人恐慌賣，但帖文講機構聯手保護，唔當作者睇跌
    if "sell-off" in e and re.search(r"while people are panic selling", t, re.I)             and re.search(r"joining forces to protect", t, re.I):
        e.remove("sell-off")
        notes.append("恐慌賣只係對比，帖文講機構保護")

    # v6：訂閱組合表係推廣
    if re.search(r"available exclusively to my x subscribers|portfolio sheet", t, re.I):
        return "neutral", b, e + ["推廣：訂閱組合表"]

    # v6：問句「Is everyone done dumping?」作者冇表態
    if "dump" in e and re.search(r"\bis everyone done dumping\s*\?", t, re.I):
        e.remove("dump")
        notes.append("問句，作者冇表態")

    # v6：歷年崩跌價位列表，後面只係問句
    if "crypto crash" in e and re.search(r"2010:\s*btc crashes", t, re.I) and re.search(r"do you understand it\s*\?", t, re.I):
        e.remove("crypto crash")
        notes.append("歷年價位列表，作者冇表態")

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
