#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract explicit BTC price levels with roles from KOL post text."""
from __future__ import annotations

import re
from typing import Any

ROLES = ("support", "resistance", "target", "conditional")

PRICE_RE = re.compile(
    r"""(?P<full>
        (?P<dollar>\$)?\s*
        (?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?
         |\d{1,3}(?:\.\d+)?)
        \s*(?P<suffix>[kK])?
    )""",
    re.X,
)

SUPPORT_WORD = re.compile(r"\b(?:support|supports|supporting)\b", re.I)  # no bare "floor"
RESIST_WORD = re.compile(r"\b(?:resistance|resistances|ceiling)\b", re.I)
# Target cue must be tied to the price (look-behind window applied separately)
TARGET_BEFORE = re.compile(
    r"(?:target(?:s|ing)?|towards?|take[- ]?profits?|\btp\b|will\s+hit|"
    r"relief\s+rally\s+towards?|squeeze\s+towards?|move\s+back\s+towards?|"
    r"head(?:s|ing)?\s+(?:back\s+)?towards?|correction\s+towards?)\s*"
    r"(?:of\s+)?(?=\$?\s*\d)",
    re.I,
)

COND_PATH = re.compile(
    r"(?:"
    r"\bif\b.{0,80}(?:above|below|holds?|hold|reclaim|lose|break|dips?)|"
    r"unless\b|otherwise\b|as\s+long\s+as\b|"
    r"invalidat\w*|"
    r"(?:risks?|opens?)\s+(?:a\s+)?(?:deeper|move|path|correction)|"
    r"below\s+\$?\d[\d,.]*\s*[kK]?\s*,?\s*(?:btc|bitcoin)?.{0,20}(?:risks?|could|may|towards?)|"
    r"above\s+\$?\d[\d,.]*\s*[kK]?\s*,?\s*(?:buyers|btc|bitcoin)?.{0,20}(?:regain|will|could)|"
    r"between\s+\$?\d|stuck\s+between|sideways\s+between|trade\s+sideways\s+between|"
    r"weekly\s+close\s+above|close\s+above\s+this\s+level|"
    r"defend\s+this\s+zone|this\s+level\s+holds|"
    r"needs?\s+to\s+(?:hit|reclaim)|"
    r"flip\s+\$?\d[\d,.]*\s*[kK]?\s+back\s+into\s+support|"
    r"lose\s+both|not\s+much\s+support\s+until|"
    r"sitting\s+between|walls?\s+of\s+bitcoin\s+buy\s+orders\s+sitting\s+between|"
    r"levels?\s+to\s+watch|"
    r"defend\s+the\s+\$?\d|"
    r"fail\s+here\s+and|"
    r"otherwise\s+the\s+\$?\d|"
    r"low\s+is\s+open\s+for\s+the\s+taking|"
    r"open\s+for\s+the\s+taking"
    r")",
    re.I,
)

BTC_CTX = re.compile(r"\b(?:btc|bitcoin|\$btc)\b", re.I)

BTC_QTY = re.compile(
    r"(?:"
    r"\d[\d,]*(?:\.\d+)?\s*(?:btc|bitcoin)\b|"
    r"(?:btc|bitcoin)\s+(?:holdings?\s+)?(?:target\s+)?(?:of\s+)?\d[\d,]*|"
    r"\d[\d,]*\s*(?:btc|bitcoin)\s+(?:year-end\s+)?target"
    r")",
    re.I,
)

OTHER_ASSET_SENT = re.compile(
    r"(?:\$ETH|\bETH\b|Ethereum|\$SOL|\bSOL\b|\$MSTR|\bMSTR\b|\$AAPL|\bAAPL\b|"
    r"\$NBIS|\bNBIS\b|\$STRC|Apple\s+shares)",
    re.I,
)

SPOT_ONLY = re.compile(
    r"(?:"
    r"(?:BREAKING|Just\s+in|JUST\s+IN).{0,60}(?:below|above|reclaim)|"
    r"(?:just|JUST)\s+(?:dropped|fell|dipped|crashed|broke|printed|jumped|pumped|reclaimed)|"
    r"(?:falls?|fell|dropped|dipped|crashed|broke)\s+below\s+\$|"
    r"(?:is\s+)?back\s+above\s+\$|"
    r"Bitcoin\s+reclaims\s+\$|"
    r"Bitcoin\s+just\s+reclaimed\s+\$"
    r")",
    re.I,
)

HARD_REJECT_SENT = re.compile(
    r"(?:"
    r"SECP\d|secp\d|"
    r"model\s+fair\s+value|fair\s+value\s*:|"
    r"realized\s+price|electrical\s+cost|hashprice|"
    r"purchase\s+price|average\s+btc\s+purchase|"
    r"traders?\b|"
    r"\$[\d,.]+\s*(?:million|billion)|"
    r"[\d,.]+\s*(?:million|billion)\s+(?:worth|in\s+longs|wiped|liquidat|fund)"
    r")",
    re.I,
)


def _parse_price(num: str, suffix: str | None, has_dollar: bool) -> float | None:
    try:
        v = float(num.replace(",", ""))
    except ValueError:
        return None
    if (suffix or "").lower() == "k":
        v *= 1000.0
    elif not has_dollar and "," not in num and v < 1000:
        return None
    return v


def _plausible(v: float) -> bool:
    return 8_000 <= v <= 500_000


def _label(v: float) -> str:
    if v >= 1000:
        k = v / 1000.0
        if abs(k - round(k)) < 0.001:
            return f"{int(round(k))}K"
        text = f"{k:.3f}".rstrip("0").rstrip(".")
        return text + "K"
    return str(int(round(v)))


def _sentence(text: str, start: int, end: int) -> str:
    """Split on newline / terminal punctuation, but not decimal points in prices."""
    def is_decimal_dot(i: int) -> bool:
        if i < 0 or i >= len(text) or text[i] != ".":
            return False
        left_ok = i > 0 and text[i - 1].isdigit()
        right_ok = i + 1 < len(text) and text[i + 1].isdigit()
        return left_ok and right_ok

    left = -1
    for i in range(start - 1, -1, -1):
        ch = text[i]
        if ch == "\n" or ch == "!" or (ch == "." and not is_decimal_dot(i)):
            left = i
            break
    right = len(text)
    for i in range(end, len(text)):
        ch = text[i]
        if ch == "\n" or ch == "!" or (ch == "." and not is_decimal_dot(i)):
            right = i
            break
    return text[left + 1 : right + 1].strip()


def _in_spans(pos: int, spans: list[tuple[int, int]]) -> bool:
    return any(a <= pos < b for a, b in spans)


def _norm_price_token(s: str) -> str:
    return re.sub(r"\s+", "", s).lower()


def _target_applies(sent: str, price_raw: str) -> bool:
    """True if a target cue is tied to this price token (before or right after)."""
    p = _norm_price_token(price_raw)
    for m in TARGET_BEFORE.finditer(sent):
        after = sent[m.end() : m.end() + 28].lstrip()
        if _norm_price_token(after[: max(len(price_raw), 1)]).startswith(p[:4]) and p in _norm_price_token(after[:24]):
            return True
        range_m = re.match(
            r"(\$?\s?\d[\d,]*(?:\.\d+)?\s*[kK]?)\s*-\s*(\$?\s?\d[\d,]*(?:\.\d+)?\s*[kK]?)",
            after,
        )
        if range_m:
            a = _norm_price_token(range_m.group(1))
            b = _norm_price_token(range_m.group(2))
            if p in (a, b):
                return True
    # will hit <price>
    if re.search(r"will\s+hit\s+" + re.escape(price_raw.strip()), sent, re.I):
        return True
    bare = re.sub(r"[\$,]", "", price_raw.strip())
    if re.search(r"will\s+hit\s+\$?\s?" + re.escape(bare), sent, re.I):
        return True
    # <price> would be the target / is the target / as the target
    if re.search(re.escape(price_raw.strip()) + r"\s+(?:would\s+be|is|as)\s+the\s+target", sent, re.I):
        return True
    if re.search(r"target\s+(?:is\s+|at\s+|of\s+)?" + re.escape(price_raw.strip()), sent, re.I):
        return True
    return False


def _role_for_clause(clause: str, price_raw: str, price_start_in_clause: int) -> str | None:
    parts = re.split(r"\b(?:while|whereas|,\s*while)\b", clause, flags=re.I)
    home = clause
    if len(parts) >= 2:
        cursor = 0
        for part in parts:
            abs_start = clause.find(part, cursor)
            abs_end = abs_start + len(part)
            if abs_start <= price_start_in_clause < abs_end:
                home = part
                break
            cursor = abs_end

    resist_at = re.search(r"resistance\w*\s+(?:is\s+)?(?:at\s+)?", home, re.I)
    support_at = re.search(r"support\w*\s+(?:is\s+)?(?:at\s+)?", home, re.I)
    if resist_at and support_at:
        if resist_at.start() < support_at.start():
            return "resistance" if price_start_in_clause < (clause.find(home) + support_at.start() if False else support_at.start()) else "support"
        # simpler: within home only one of them usually
    if resist_at and not support_at:
        return "resistance"
    if support_at and not resist_at:
        return "support"
    if RESIST_WORD.search(home) and not SUPPORT_WORD.search(home):
        return "resistance"
    if SUPPORT_WORD.search(home) and not RESIST_WORD.search(home):
        # "flip X back into support" / "not much support until X"
        return "support"
    if RESIST_WORD.search(home) and SUPPORT_WORD.search(home):
        r = RESIST_WORD.search(home)
        s = SUPPORT_WORD.search(home)
        assert r and s
        return "resistance" if abs(r.start() - price_start_in_clause) <= abs(s.start() - price_start_in_clause) else "support"

    if _target_applies(home, price_raw) or _target_applies(clause, price_raw):
        return "target"

    if COND_PATH.search(clause) or re.search(r"\bbetween\b", clause, re.I):
        return "conditional"

    # "reclaim $X" as a condition when accompanied by unless/need/if — COND_PATH handles
    return None



def _parse_level_lists(cleaned: str, meta: dict[str, Any], order_start: int) -> list[dict[str, Any]]:
    """Parse 'Next major levels:' / 'levels to watch' price lists as conditional."""
    out: list[dict[str, Any]] = []
    order = order_start
    for m in re.finditer(
        r"(?:next\s+major\s+levels?|levels?\s+to\s+watch|key\s+levels?)\s*:?[\s\S]{0,220}",
        cleaned,
        re.I,
    ):
        chunk = m.group(0)
        # stop early at unless/if reclaim sentence if present after list — keep chunk
        excerpt = _sentence(cleaned, m.start(), min(m.end(), m.start() + 120))[:180]
        for pm in PRICE_RE.finditer(chunk):
            v = _parse_price(pm.group("num"), pm.group("suffix"), bool(pm.group("dollar")))
            if v is None or not _plausible(v):
                continue
            # skip the reclaim threshold in 'Unless bulls reclaim $49K' if that appears in same chunk after unless
            local = chunk[max(0, pm.start() - 30) : pm.end() + 5]
            if re.search(r"reclaim\s+" + re.escape(pm.group("full").strip()), local, re.I):
                continue
            out.append(
                {
                    "price": int(round(v)),
                    "priceLabel": _label(v),
                    "role": "conditional",
                    "username": meta.get("username"),
                    "postId": meta.get("id"),
                    "url": meta.get("url"),
                    "created_at": meta.get("created_at"),
                    "orderInPost": order,
                    "excerpt": excerpt or chunk[:180],
                    "matched": pm.group("full").strip(),
                    "_pos": m.start() + pm.start(),
                }
            )
            order += 1
    return out

def _fix_support_resist_lists(cleaned: str, meta: dict[str, Any], order_start: int) -> list[dict[str, Any]]:
    """Parse 'resistance is at A and B, while the support is at C and D'."""
    out: list[dict[str, Any]] = []
    order = order_start
    patterns = [
        (
            re.compile(
                r"resistance\w*\s+(?:is\s+)?(?:at\s+)?(?P<res>[^.\n]{0,90}?)(?:while|,\s*while|whereas)\s+"
                r"(?:the\s+)?support\w*\s+(?:is\s+)?(?:at\s+)?(?P<sup>[^.\n]{0,90})",
                re.I,
            ),
            ("res", "sup"),
        ),
        (
            re.compile(
                r"support\w*\s+(?:is\s+)?(?:at\s+)?(?P<sup>[^.\n]{0,90}?)(?:while|,\s*while|whereas)\s+"
                r"(?:the\s+)?resistance\w*\s+(?:is\s+)?(?:at\s+)?(?P<res>[^.\n]{0,90})",
                re.I,
            ),
            ("res", "sup"),
        ),
    ]
    for cre, _ in patterns:
        for m_struct in cre.finditer(cleaned):
            excerpt = _sentence(cleaned, m_struct.start(), m_struct.end())[:180]
            for group_name, role in (
                ("res", "resistance"),
                ("sup", "support"),
            ):
                chunk = m_struct.group(group_name)
                for pm in PRICE_RE.finditer(chunk):
                    v = _parse_price(pm.group("num"), pm.group("suffix"), bool(pm.group("dollar")))
                    if v is None or not _plausible(v):
                        continue
                    out.append(
                        {
                            "price": int(round(v)),
                            "priceLabel": _label(v),
                            "role": role,
                            "username": meta.get("username"),
                            "postId": meta.get("id"),
                            "url": meta.get("url"),
                            "created_at": meta.get("created_at"),
                            "orderInPost": order,
                            "excerpt": excerpt,
                            "matched": pm.group("full").strip(),
                            "_pos": m_struct.start(group_name) + pm.start(),
                        }
                    )
                    order += 1
    return out



def _split_sentences(text: str) -> list[tuple[int, str]]:
    parts: list[tuple[int, str]] = []
    start = 0
    i = 0
    while i < len(text):
        ch = text[i]
        decimal = ch == "." and i > 0 and text[i - 1].isdigit() and i + 1 < len(text) and text[i + 1].isdigit()
        if ch in "\n!" or (ch == "." and not decimal):
            chunk = text[start:i + 1].strip()
            if chunk:
                parts.append((start, chunk))
            start = i + 1
        i += 1
    tail = text[start:].strip()
    if tail:
        parts.append((start, tail))
    return parts


def _prices_in(chunk: str) -> list[tuple[int, float, str, str]]:
    found = []
    for pm in PRICE_RE.finditer(chunk):
        raw = pm.group("full")
        num = pm.group("num")
        suffix = pm.group("suffix")
        has_dollar = bool(pm.group("dollar"))
        if not has_dollar and not suffix and "," not in num:
            continue
        v = _parse_price(num, suffix, has_dollar)
        if v is None or not _plausible(v):
            continue
        found.append((pm.start(), v, raw.strip(), _label(v)))
    return found


def _cross_sentence_levels(cleaned: str, meta: dict[str, Any]) -> list[dict[str, Any]]:
    """價位喺上一句，角色喺下一句先講，例如 golden pocket 之後先講 if。"""
    sents = _split_sentences(cleaned)
    out: list[dict[str, Any]] = []
    for i, (pos, sent) in enumerate(sents):
        nxt = sents[i + 1][1] if i + 1 < len(sents) else ""
        prev = sents[i - 1][1] if i > 0 else ""
        take = []
        role = None
        if re.search(r"golden\s+pocket", sent, re.I) and re.search(r"that'?s\s+where|need\s+to\s+show\s+up|if\b", nxt, re.I):
            take = _prices_in(sent)
            role = "conditional"
        elif re.search(r"defend\s+this\s+level|fumble\s+this", sent, re.I):
            take = _prices_in(prev) or _prices_in(sent)
            role = "conditional"
        if not take or role is None:
            continue
        excerpt = (sent + " " + nxt).strip()
        if len(excerpt) > 180:
            excerpt = excerpt[:177] + "…"
        for local, v, raw, label in take:
            out.append({
                "price": int(round(v)),
                "priceLabel": label,
                "role": role,
                "username": meta.get("username"),
                "postId": meta.get("id"),
                "url": meta.get("url"),
                "created_at": meta.get("created_at"),
                "orderInPost": 0,
                "excerpt": excerpt,
                "matched": raw,
                "_pos": pos + local,
            })
    return out


def extract_levels_from_text(text: str, meta: dict[str, Any]) -> list[dict[str, Any]]:
    if not text or not BTC_CTX.search(text):
        return []

    cleaned = re.sub(r"https?://\S+", " ", text).replace("&amp;", "&")
    # Normalize en/em dashes for ranges
    cleaned = cleaned.replace("–", "-").replace("—", "-")
    qty_spans = [(m.start(), m.end()) for m in BTC_QTY.finditer(cleaned)]

    out: list[dict[str, Any]] = []
    order = 0

    # Prefer structured support/resistance lists first
    structured = _fix_support_resist_lists(cleaned, meta, order)
    out.extend(structured)
    order += len(structured)
    listed = _parse_level_lists(cleaned, meta, order)
    out.extend(listed)
    order += len(listed)
    structured_keys = {(x["price"], x["role"]) for x in structured}
    structured_keys |= {(x["price"], x["role"]) for x in listed}

    for m in PRICE_RE.finditer(cleaned):
        if _in_spans(m.start(), qty_spans):
            continue

        raw = m.group("full")
        num = m.group("num")
        suffix = m.group("suffix")
        has_dollar = bool(m.group("dollar"))
        if not has_dollar and not suffix and "," not in num:
            continue

        v = _parse_price(num, suffix, has_dollar)
        if v is None or not _plausible(v):
            continue

        near = cleaned[max(0, m.start() - 16) : min(len(cleaned), m.end() + 16)]
        if re.search(r"\b(?:btc|bitcoin)\b", near, re.I) and not has_dollar and not suffix:
            continue
        if re.search(r"(?:btc|bitcoin).{0,12}target|target.{0,12}(?:btc|bitcoin)", cleaned[max(0, m.start() - 40) : m.end() + 40], re.I):
            # holdings target like "100,000 BTC target"
            if not has_dollar and (not suffix or float(num.replace(",", "")) >= 1000 and (suffix or "").lower() != "k"):
                # 100,000 BTC — qty. $100k price target still OK if dollar/k and BTC context is price
                if re.search(r"\d[\d,]+\s*(?:btc|bitcoin)\s+target|(?:btc|bitcoin)\s+target", cleaned[max(0, m.start() - 40) : m.end() + 40], re.I):
                    continue

        sent = _sentence(cleaned, m.start(), m.end())
        if HARD_REJECT_SENT.search(sent):
            continue
        # 轉述 Kalshi 等第三方預測，唔當 KOL 自己講嘅價位
        if re.search(r"\bkalshi\b", sent, re.I):
            continue
        # 描述而家卡喺邊個區間，唔係之後要睇嘅位
        if re.search(r"\b(?:is|are|was|were)\s+stuck\s+between\b", sent, re.I):
            continue
        if re.search(r"@McDonalds|hire\s+me\s+back", sent, re.I):
            continue
        if OTHER_ASSET_SENT.search(sent):
            # Keep BTC prices in mixed sentences only if BTC cue owns this price locally
            local = cleaned[max(0, m.start() - 28) : min(len(cleaned), m.end() + 28)]
            if not BTC_CTX.search(local):
                continue
            if re.search(r"(?:\$ETH|\bETH\b|Ethereum)", sent, re.I) and v < 10_000:
                continue

        idx_in_sent = sent.lower().find(raw.strip().lower())
        if idx_in_sent < 0:
            # try without spaces
            idx_in_sent = 0

        role = _role_for_clause(sent, raw, idx_in_sent)
        # "$43.9K-$44.8K golden pocket" — treat adjacent golden pocket as conditional zone
        if role is None:
            # only same-sentence adjacency, e.g. "$43.9K-$44.8K golden pocket"
            if re.search(re.escape(raw.strip()) + r".{0,20}golden\s+pocket|golden\s+pocket.{0,20}" + re.escape(raw.strip()), sent, re.I):
                role = "conditional"
            elif re.search(r"\$?\s?\d[\d,]*(?:\.\d+)?\s*[kK]?\s*-\s*" + re.escape(raw.strip()) + r".{0,16}golden\s+pocket", sent, re.I):
                role = "conditional"
        if role is None and re.search(r"key\s+levels?", sent, re.I) and re.search(r"defend", sent, re.I):
            role = "conditional"
        if role is None and re.search(r"could\s+come", sent, re.I):
            role = "target"
        if role is None and re.search(r"interesting\s+level", sent, re.I):
            role = "conditional"
        if role is None:
            continue

        # Spot-only headlines: drop unless real path / support / resist / tied target
        if SPOT_ONLY.search(sent):
            has_path = bool(COND_PATH.search(sent)) or bool(re.search(r"\bbetween\b", sent, re.I))
            has_sr = bool(SUPPORT_WORD.search(sent) or RESIST_WORD.search(sent))
            has_tgt = _target_applies(sent, raw)
            if not (has_path or has_sr or has_tgt):
                continue
            # pure reclaim/back-above spot still slips if COND_PATH matched "reclaim" alone — gate it
            if re.search(r"(?:reclaims?|reclaimed|back\s+above)\s+\$", sent, re.I) and not re.search(
                r"(?:\bif\b|unless|needs?|otherwise|between|support|resistance|towards?|will\s+hit)",
                sent,
                re.I,
            ):
                continue

        # Skip if already captured as structured S/R with same price+role
        if (int(round(v)), role) in structured_keys:
            continue
        # If structured already has this price as support/resist, don't also add wrong role from same post's other clause? Allow conditional+support.

        excerpt = sent if len(sent) <= 180 else sent[:177] + "…"
        out.append(
            {
                "price": int(round(v)),
                "priceLabel": _label(v),
                "role": role,
                "username": meta.get("username"),
                "postId": meta.get("id"),
                "url": meta.get("url"),
                "created_at": meta.get("created_at"),
                "orderInPost": order,
                "excerpt": excerpt,
                "matched": raw.strip(),
                "_pos": m.start(),
            }
        )
        order += 1

    out.extend(_cross_sentence_levels(cleaned, meta))
    for item in out:
        if "_pos" in item:
            continue
        token = item.get("matched") or ""
        idx = cleaned.find(token) if token else -1
        item["_pos"] = idx if idx >= 0 else 10**9

    # 同一帖同一價：有支撐／壓力／目標就唔再留條件位
    by_price: dict[int, set[str]] = {}
    for item in out:
        by_price.setdefault(item["price"], set()).add(item["role"])

    seen: set[tuple] = set()
    deduped: list[dict[str, Any]] = []
    for item in out:
        roles = by_price.get(item["price"], set())
        if item["role"] == "conditional" and roles & {"support", "resistance", "target"}:
            same_sentence = any(
                other is not item
                and other["price"] == item["price"]
                and other["role"] in {"support", "resistance", "target"}
                and (
                    (other.get("excerpt") or "") == (item.get("excerpt") or "")
                    or ((other.get("excerpt") or "") and (other.get("excerpt") or "") in (item.get("excerpt") or ""))
                    or ((item.get("excerpt") or "") and (item.get("excerpt") or "") in (other.get("excerpt") or ""))
                )
                for other in out
            )
            if same_sentence:
                continue
        key = (item["price"], item["role"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    deduped.sort(key=lambda x: x.get("_pos", 10**9))
    for i, item in enumerate(deduped):
        item["orderInPost"] = i
        item.pop("_pos", None)
    return deduped


def extract_all(posts: list[dict[str, Any]]) -> dict[str, Any]:
    marks: list[dict[str, Any]] = []
    for p in posts:
        marks.extend(
            extract_levels_from_text(
                p.get("text") or "",
                {
                    "username": p.get("username"),
                    "id": p.get("id"),
                    "url": p.get("url"),
                    "created_at": p.get("created_at"),
                },
            )
        )
    by_role = {r: 0 for r in ROLES}
    posts_with: set[str] = set()
    for m in marks:
        by_role[m["role"]] = by_role.get(m["role"], 0) + 1
        posts_with.add(str(m.get("postId")))
    ladder = sorted(marks, key=lambda x: (-x["price"], x.get("orderInPost") or 0, x.get("username") or ""))
    return {
        "marks": ladder,
        "stats": {
            "markCount": len(marks),
            "postCount": len(posts_with),
            "byRole": by_role,
            "note": "只標帖文自己寫明嘅 BTC 價位角色（目標／支撐／壓力／條件位）。圖入面先有、文字冇寫嘅標唔到。唔係倉位建議。",
        },
    }


if __name__ == "__main__":
    import json
    from pathlib import Path

    raw = json.loads(Path("/workspace/kol-sentiment/data/posts-raw.json").read_text())
    KOL = {
        "saylor",
        "100trillionUSD",
        "AshCrypto",
        "LLuciano_BTC",
        "MMCrypto",
        "cryptorover",
        "carlmoon",
        "danheld",
        "CryptoCapo_",
        "CryptoHayes",
    }
    posts = [p for p in (raw.get("posts") or []) if p.get("username") in KOL]
    result = extract_all(posts)
    print("marks", result["stats"]["markCount"], "posts", result["stats"]["postCount"])
    print("byRole", result["stats"]["byRole"])
    for m in result["marks"]:
        print(f"{m['priceLabel']:>8} {m['role']:<12} @{m['username']} :: {m['excerpt'][:120].replace(chr(10),' ')}")
