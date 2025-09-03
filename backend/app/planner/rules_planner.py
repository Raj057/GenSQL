import re
from typing import TypedDict, List, Dict

class Plan(TypedDict, total=False):
    tables: List[str]
    joins: List[Dict]
    selects: List[Dict]
    filters: List[Dict]
    group_by: List[str]
    order_by: List[List[str]]
    limit: int

table_re = re.compile(r"\bfrom\s+([A-Za-z0-9_]+)\b", re.I)
top_re   = re.compile(r"\btop\s+(\d+)\b", re.I)
count_re = re.compile(r"\bcount\b", re.I)
by_re    = re.compile(r"\bby\s+([A-Za-z0-9_,\s]+)$", re.I)

def plan(question: str, schema_text: str) -> Plan:
    q = question.strip()
    table = None
    m = table_re.search(q)
    if m:
        table = m.group(1)
    else:
        # naive: pick first table mentioned in schema text
        m2 = re.search(r"Table\s+([A-Za-z0-9_]+)\s+with columns", schema_text)
        if m2:
            table = m2.group(1)
    if not table:
        return {"tables": [], "selects": [], "limit": 10}

    limit = 10
    mt = top_re.search(q)
    if mt:
        limit = int(mt.group(1))

    selects = [{"col":"*", "table":None}]
    group_by: List[str] = []
    order_by: List[List[str]] = []

    if count_re.search(q):
        # e.g. "count by city from customers top 10"
        selects = [{"expr":"COUNT(*)", "as":"cnt"}]
        mb = by_re.search(q)
        if mb:
            cols = [c.strip() for c in mb.group(1).split(",") if c.strip()]
            group_by = cols
            selects = [{"col": c, "table": table} for c in cols] + [{"expr":"COUNT(*)","as":"cnt"}]
            order_by = [["cnt","DESC"]]

    return {
        "tables": [table],
        "selects": selects,
        "group_by": group_by,
        "order_by": order_by,
        "limit": limit
    }
