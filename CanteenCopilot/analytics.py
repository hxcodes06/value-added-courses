"""Policy retrieval and read-only, parameterized analytics for one canteen week."""
import csv
import io
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from math import log, sqrt
from pathlib import Path

DATA = Path(__file__).resolve().parent
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
STATUSES = {"paid", "cancelled", "refunded"}
FIELDS = "order_id day item status amount_inr".split()
RULES = json.loads((DATA / "handbook.json").read_text(encoding="utf8"))
RULE_BY_ID = {rule["id"]: rule for rule in RULES}


class QuestionError(ValueError):
    pass


def read_orders(text=None):
    """Validate new CSVs in memory. The bundled data is never overwritten."""
    if text is None:
        text = (DATA / "orders.csv").read_text(encoding="utf-8-sig")
    if not isinstance(text, str) or len(text) > 500_000:
        raise QuestionError("Choose a CSV smaller than 500 KB.")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
    if sorted(reader.fieldnames or []) != sorted(FIELDS):
        raise QuestionError("Use these CSV columns — " + ", ".join(FIELDS))
    records, ids = [], set()
    for i, raw in enumerate(reader, 2):
        if len(records) >= 2000:
            raise QuestionError("Use up to 2,000 orders per week.")
        if None in raw or None in raw.values():
            raise QuestionError(f"Check the column count on row {i}.")
        order, day, item, status, value = (raw[k].strip() for k in FIELDS)
        day, status = day.title(), status.lower().replace("canceled", "cancelled")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", order) or order in ids:
            raise QuestionError(f"Row {i} needs a unique order ID using letters, digits, _ or -.")
        if not 1 <= len(item) <= 64 or not item[0].isalnum() or not item.isprintable():
            raise QuestionError(f"Check the item name on row {i}.")
        if status not in STATUSES or day not in DAYS or not re.fullmatch(r"[0-9]{1,7}", value):
            raise QuestionError(f"Row {i} needs a weekday, a valid status and whole rupees.")
        records.append((order, day, item, status, int(value)))
        ids.add(order)
    if not records:
        raise QuestionError("The CSV has no order rows.")
    return records


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("’", "'").replace("'s", ""))


class PolicyIndex:
    """Sparse TF-IDF vectors over the policy aliases, one small index in memory."""
    def __init__(self):
        documents = [(r, tokens(a)) for r in RULES for a in r["aliases"]]
        df = Counter(word for _, terms in documents for word in set(terms))
        self.idf = {w: 1 + log((1 + len(documents)) / (1 + count)) for w, count in df.items()}
        self.entries = [(r, words, self.vector(words)) for r, words in documents]

    def vector(self, words):
        counts = Counter(words)
        weights = {w: c * self.idf.get(w, 0) for w, c in counts.items()}
        length = sqrt(sum(v*v for v in weights.values())) or 1
        return {w: v / length for w, v in weights.items()}

    def find(self, words):
        # Combine phrase specificity with cosine similarity. Reject weak matches.
        query = self.vector(words)
        candidates = []
        for rule, phrase, vector in self.entries:
            if not set(phrase) <= set(words):
                continue
            exact = any(words[i:i+len(phrase)] == phrase for i in range(len(words)))
            if not exact and len(phrase) < 2:
                continue
            similarity = sum(query[w]*v for w, v in vector.items())
            score = similarity + (0.18 if exact else 0) + 0.08 * len(phrase)
            candidates.append((score, rule, " ".join(phrase)))
        if not candidates:
            raise QuestionError("Try net sales, gross sales, refunds, order counts, average order value or the most popular item.")
        _, rule, phrase = max(candidates, key=lambda x: x[0])
        return rule, phrase


INDEX = PolicyIndex()
# An unfamiliar qualifier could change the answer. Ask for clarification in that case.
KNOWN_WORDS = {w for rule in RULES for alias in rule["aliases"] for w in tokens(alias)}
KNOWN_WORDS.update(d.lower() for d in DAYS)
KNOWN_WORDS.update(d[:3].lower() for d in DAYS)
KNOWN_WORDS.update("""
a about across all an and any are as at available best between bill bills bring by
calculate calculated can canteen college compare compared counted cups daily day days
define definition did difference do does during each earn earned entire explain fewer food
for from full generate generated get give got had has have higher highest how i in include
included includes into is it least list lower lowest made make many maximum me mean meaning
means menu minimum money more most much my number of on only or our out over per placed
please provide receive received recorded result sample see show sold spent sum summary
tell than that the their there they this through to total versus vs was we week weekly
were what when where which whole with worst you
""".split())


def interpret(question, records):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 300:
        raise QuestionError("Enter a question of up to 300 characters.")
    words = tokens(question)
    normalized = " ".join(words)
    for original, replacement in {
        "sales after refunds": "net sales", "revenue after refunds": "net revenue",
        "orders were placed": "orders", "orders placed": "orders",
        "did they make": "did we make", "did they earn": "did we earn",
        "how much was earned": "revenue", "sold the most food": "most paid orders",
        "which day sold the most": "which day had the most paid orders",
        "how much did we collect": "net sales", "earnings after refunds": "net sales",
        "orders did we receive": "orders", "were sold": "sold",
        "how much was refunded": "refund amount",
        "sales excluding refunds": "net sales", "total number of orders": "orders",
        "week summary": "net sales", "weekly summary": "net sales",
        "most popular menu item": "most popular item",
        "best selling menu item": "best selling item"
    }.items():
        normalized = normalized.replace(original, replacement)
    words = normalized.split()
    vocab = set(words)
    if vocab & {"profit", "profits", "loss", "cost", "costs", "expenses", "expense", "margin"}:
        raise QuestionError("Profit needs both sales and costs. This file has no cost data, so I can only report sales.")
    if vocab & {"forecast", "predict", "next", "yesterday", "today", "tomorrow", "month", "year",
                "hour", "morning", "evening", "last", "percentage", "percent", "tax", "rate",
                "median", "cash", "upi", "discount", "after", "except", "excluding", "without"} or any(w.isdigit() for w in vocab):
        raise QuestionError("Use one metric for the sample week or a named day. Dates, time filters and forecasts are unavailable.")
    if ({"gross", "net"} <= vocab or ("and" in vocab and "sales" in vocab and vocab & {"refunds","orders","refund"})):
        raise QuestionError("Please choose one metric at a time, such as Friday net sales.")
    available = [d for d in DAYS if any(row[1] == d for row in records)]
    asked = [d for d in DAYS if d.lower() in vocab or d[:3].lower() in vocab]
    if any(d not in available for d in asked):
        raise QuestionError("No rows for that day. The file covers " + ", ".join(available) + ".")
    if len(asked) > 2 or (len(asked) == 2 and "to" in vocab and "compare" not in vocab):
        raise QuestionError("Ask for a single day, compare two named days or use the whole week.")
    if len(asked) == 2:
        asked.sort(key=lambda d: min(i for i,w in enumerate(words) if w in {d.lower(),d[:3].lower()}))
    if len(asked)==2 and not vocab & {"sales","refunds","orders","order","revenue","refund","cancellations","average","paid","gross","cancelled","amount"}:
        words += ["net", "sales"]
    if "busiest" in vocab and not vocab & {"orders","sales","revenue"}:
        words += ["placed", "orders"]
    if "average" in vocab and "orders" in vocab and "paid" not in vocab and "value" not in vocab:
        raise QuestionError("For a mean bill, try average order value.")
    if "average" in vocab and not vocab & {"order", "orders", "bill", "ticket","spend","sale"}:
        raise QuestionError("Try “average order value” for the average paid bill.")
    if "how" in vocab and "many" in vocab and "refunded" in vocab:
        words += ["refunded", "orders"]
    # Recognize menu items before metric matching. Use the exact menu name as a bound value.
    found = []
    for item in sorted({r[2] for r in records}, key=len, reverse=True):
        phrase = tokens(item)
        if phrase and any(words[i:i+len(phrase)] == phrase for i in range(len(words))):
            if not any(item.lower() in f.lower() for f in found):
                found.append(item)
    if len(found) > 1:
        raise QuestionError("Ask for one menu item at a time.")
    item = found[0] if found else None
    if "refunded" in vocab and vocab & {"amount","money","value","much"}:
        words = ["refund", "amount"]
    elif "sold" in vocab and ("many" in vocab or item):
        words = ["paid","orders"]
    elif item and not vocab & {"orders","order","revenue","sales","refunds","refund","gross","average"}:
        words += ["net","sales"]
    rule, match = INDEX.find(words)
    if ("cancelled" in vocab or "canceled" in vocab) and vocab & {"amount","value","money","sales"}:
        raise QuestionError("Cancelled orders are unpaid. Ask for cancelled orders to see their count.")
    if rule["operation"] == "top" and (item or len(asked) > 1):
        raise QuestionError("Ask for the most popular item for one day or for the week.")
    if rule["operation"] == "count" and vocab & {"amount", "money", "value"}:
        raise QuestionError("For an amount, try net sales or refunds.")
    unfamiliar = vocab - KNOWN_WORDS - set(tokens(item or ""))
    if unfamiliar:
        raise QuestionError("I couldn’t match that filter. Try a sample question or use an exact item name.")
    kind = "number"
    if not asked and (vocab & {"define","mean","means","definition","explain","meaning","calculated"}
                      or {"how","calculate"} <= vocab
                      or normalized in {"what is "+rule["name"], "what are "+rule["name"]}):
        kind = "definition"
    if len(asked) == 2:
        kind = "compare"
    elif not asked and rule["operation"] != "top" and vocab & {"highest","best","most","busiest","lowest","least","worst","top","maximum","minimum"}:
        kind = "min" if vocab & {"lowest","least","worst","minimum"} else "max"
    return {"day": asked, "days": available, "kind": kind, "item": item, "rule": rule, "match": match}


def money(amount):
    if amount is None:
        return "No paid orders"
    return "₹" + (f"{amount:,.0f}" if amount == int(amount) else f"{amount:,.2f}")


def display(rule, number):
    return str(number) if rule["operation"] in {"count", "top"} else money(number)


def calculate(plan, records):
    """Only the operation in a retrieved rule can choose a SQL expression."""
    rule, item = plan["rule"], plan["item"]
    op = rule["operation"]
    expr = {"sum":"SUM(amount_inr)", "count":"COUNT(*)", "avg":"AVG(amount_inr)", "top":"COUNT(*)"}[op]
    status = rule["statuses"]
    where = "status IN (" + ", ".join("?" for _ in status) + ")"
    params = list(status)
    if item:
        where += " AND item = ?"
        params.append(item)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY, day TEXT, item TEXT, status TEXT, amount_inr INTEGER)")
        db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", records)
        db.execute("PRAGMA query_only=ON")
        sql = f"SELECT day, {expr} FROM orders WHERE {where} GROUP BY day"
        daily = dict(db.execute(sql, params))
        series = [{"day":d, "value":daily.get(d, None if op == "avg" else 0)} for d in plan["days"]]
        for point in series:
            point["label"] = display(rule, point["value"])
        chosen, kind = plan["day"][:], plan["kind"]
        if kind in {"max", "min"}:
            values = [p["value"] for p in series if p["value"] is not None]
            if not values:
                raise QuestionError("There are no matching paid orders.")
            best = (max if kind == "max" else min)(values)
            chosen = [p["day"] for p in series if p["value"] == best]
        if chosen:
            where += " AND day IN (" + ", ".join("?" for _ in chosen) + ")"
            params.extend(chosen)
        sql = f"SELECT {expr} FROM orders WHERE {where}"
        value = db.execute(sql, params).fetchone()[0]
        if value is None and op != "avg":
            value = 0
        if kind == "compare":
            sql = f"SELECT day, {expr} FROM orders WHERE {where} GROUP BY day"
        if op == "top":
            sql = f"SELECT item, COUNT(*) AS n FROM orders WHERE {where} GROUP BY item ORDER BY n DESC, item"
            ranking = list(db.execute(sql, params))
            winners = [name for name,n in ranking if n == ranking[0][1]]
            value = ranking[0][1] if ranking else 0
        ids = [row[0] for row in db.execute(f"SELECT order_id FROM orders WHERE {where}", params)]
    period = " & ".join(chosen) if chosen else "Full week"
    title = rule["name"].capitalize() + (" · " + item if item else "")
    note = rule["rule"]
    stat = display(rule, value)
    if kind == "definition":
        stat = rule["name"].capitalize()
        period = "Handbook"
    elif op == "top":
        stat = ", ".join(winners) if winners else "No paid orders"
        note = (f"Each tied item has {value} paid order{'s' if value != 1 else ''}." if len(winners)>1 else
                f"{value} paid order{'s' if value != 1 else ''}." if winners else "No paid items were found.")
    elif kind == "compare":
        a, b = [daily.get(d, None if op == "avg" else 0) for d in chosen]
        stat = display(rule, a) + " vs " + display(rule, b)
        if a is None or b is None:
            note = "Both days need paid orders for a comparison."
        elif a == b:
            note = "Both days have the same result."
        else:
            hi, lo = chosen if a>b else chosen[::-1]
            note = f"{hi} was higher than {lo} by {display(rule, abs(a-b))}."
    elif kind in {"min","max"}:
        stat = period
        note = ("Highest" if kind=="max" else "Lowest") + " daily result was " + display(rule,value) + "."
        period = "Full week"
    elif op == "sum" and ids and len(ids)<=5:
        parts = [money(r[4]) for r in records if r[0] in ids]
        note = " + ".join(parts) + " = " + stat + ". " + note if len(parts)>1 else note
    return {"metric":rule["name"], "title":title, "period":period, "stat":stat, "note":note, "series":series,
            "ids":ids, "days":chosen, "operation":op, "kind":kind, "item":item,
            "rule":rule["rule"], "source":rule["id"], "match":plan["match"],
            "sql":sql, "parameters":params}
