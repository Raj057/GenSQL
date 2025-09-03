import re
import sqlglot
from sqlglot import exp as E
from typing import List, Union, Dict, Any

_AS_RE = re.compile(r"^(?P<expr>.+?)\s+AS\s+(?P<alias>[A-Za-z_][A-Za-z0-9_]*)$", re.I)

def _parse_expr(s: str) -> E.Expression:
    return sqlglot.parse_one(s)

def _select_node(sel: Union[str, Dict[str, Any]]):
    if isinstance(sel, str):
        s = sel.strip()
        # STAR or TABLE.STAR
        if s == "*" or s.endswith(".*"):
            if s == "*":
                return E.Star()
            table = s[:-2]  # drop .*
            return E.Star(this=table)
        # expr [AS alias]
        m = _AS_RE.match(s)
        if m:
            expr = _parse_expr(m.group("expr"))
            alias = m.group("alias")
            return E.alias_(expr, alias)
        # bare expression/column
        return _parse_expr(s)

    # dict case
    if "expr" in sel and sel["expr"]:
        expr = _parse_expr(sel["expr"])
        alias = sel.get("as")
        return E.alias_(expr, alias) if alias else expr

    col = sel.get("col", "*")
    table = sel.get("table")

    if col == "*":
        return E.Star(this=table) if table else E.Star()

    # dotted name -> parse as expression
    if "." in col:
        return _parse_expr(col)

    return E.column(col, table=table) if table else E.column(col)

def build_sql(plan: dict, dialect: str = "duckdb") -> str:
    tables: List[str] = plan.get("tables", [])
    if not tables:
        raise ValueError("Plan missing tables")

    query = E.Select().from_(E.Table(this=tables[0]))

    # SELECT
    selects = plan.get("selects", [])
    if selects:
        for s in selects:
            query = query.select(_select_node(s))
    else:
        query = query.select(E.Star())

    # Joins: ensure we have at least the first table, then add joins
    present_tables = {tables[0]}
    join_count = 0
    for j in plan.get("joins", []):
        lt = j.get("left_table"); rt = j.get("right_table")
        lo = j.get("left_on");    ro = j.get("right_on")
        jt = (j.get("type") or "inner").lower()
        if not (lt and rt and lo and ro):
            raise ValueError(f"Incomplete join entry: {j}")

        on_expr = E.EQ(
            this=E.column(lo, table=lt),
            expression=E.column(ro, table=rt),
        )

        query = query.join(
            E.Table(this=rt),
            on=on_expr,
            join_type=jt  # sqlglot wants 'join_type'
        )
        present_tables.add(rt)
        present_tables.add(lt)
        join_count += 1

    # SAFETY-NET: only if NO joins attached, add CROSS to make tables bind
    if join_count == 0:
        for t in plan.get("tables", [])[1:]:
            if t not in present_tables:
                query = query.join(E.Table(this=t), join_type="cross")
                present_tables.add(t)


    # WHERE (allow strings or {'expr': ...})
    if plan.get("filters"):
        conds = []
        for f in plan["filters"]:
            if isinstance(f, str):
                conds.append(_parse_expr(f))
            elif isinstance(f, dict) and f.get("expr"):
                conds.append(_parse_expr(f["expr"]))
        if conds:
            from functools import reduce
            query = query.where(reduce(lambda a, b: E.and_(a, b), conds))

    # GROUP BY: parse every string as an expression, then UNPACK
    if plan.get("group_by"):
        group_exprs = []
        for g in plan["group_by"]:
            if isinstance(g, str):
                group_exprs.append(_parse_expr(g))
            elif isinstance(g, dict) and g.get("expr"):
                group_exprs.append(_parse_expr(g["expr"]))
        if group_exprs:
            query = query.group_by(*group_exprs)

    # ORDER BY: parse expression part; keep direction
    if plan.get("order_by"):
        orders = []
        for ob in plan["order_by"]:
            if isinstance(ob, str):
                parts = ob.strip().rsplit(" ", 1)
                if len(parts) == 2 and parts[1].upper() in {"ASC", "DESC"}:
                    expr_s, direction = parts[0], parts[1].upper()
                else:
                    expr_s, direction = ob, "ASC"
                expr = _parse_expr(expr_s)
                orders.append(E.Ordered(this=expr, desc=(direction == "DESC")))
            elif isinstance(ob, list) and ob:
                col = ob[0]; dir_ = (ob[1] if len(ob) > 1 else "ASC").upper()
                expr = _parse_expr(col if isinstance(col, str) else str(col))
                orders.append(E.Ordered(this=expr, desc=(dir_ == "DESC")))
            elif isinstance(ob, dict):
                col = ob.get("column") or ob.get("col") or ob.get("expr")
                dir_ = (ob.get("order") or ob.get("direction") or "ASC").upper()
                if col:
                    expr = _parse_expr(col)
                    orders.append(E.Ordered(this=expr, desc=(dir_ == "DESC")))
        if orders:
            query = query.order_by(*orders)

    if plan.get("limit"):
        query = query.limit(int(plan["limit"]))

    return query.sql(dialect=dialect)
