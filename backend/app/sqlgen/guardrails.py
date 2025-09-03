import re, sqlglot

DDL_DML = re.compile(r"\b(INSERT|UPDATE|DELETE|ALTER|DROP|TRUNCATE|CREATE)\b", re.I)

def assert_safe(sql: str):
    if DDL_DML.search(sql):
        raise ValueError("Destructive statements are not allowed.")
    # parse to ensure syntax is fine
    sqlglot.parse_one(sql)
