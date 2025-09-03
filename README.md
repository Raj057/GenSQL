# GenSQL — Text-to-SQL (Backend + Frontend)

A lightweight system that converts natural-language questions into safe SQL and shows a quick preview of results.

## What it is
- **Backend (FastAPI + DuckDB):** Receives your question, generates **SELECT-only** SQL, runs it safely in a local DuckDB “sandbox,” and returns a small preview.
- **RAG (Embeddings + FAISS):** Before planning SQL, it retrieves the most relevant parts of your schema so the model focuses on the right tables/columns.
- **Planner:** Uses an **LLM planner (Groq)** to produce a JSON query plan; falls back to a **rules-based planner** if no key is available.
- **Compiler (sqlglot AST):** Turns the plan into SQL, adds guardrails to block DDL/DML, and executes only if safe.
- **Frontend (React + Vite):** Simple UI to register data, ask questions, and view results.

## How it works (in 7 steps)
1. **Register** your schema (CSV/XLSX or DDL) → get a `schema_id`.
2. **Index** the schema text with sentence-transformer embeddings in **FAISS**.
3. **Ask** a question with the `schema_id`.
4. **Retrieve** top-k schema snippets (tables/columns) relevant to the question.
5. **Plan**: LLM returns a JSON plan (tables, joins, filters…), else rules planner.
6. **Compile**: Build safe **SELECT** SQL via AST; block any DDL/DML.
7. **Preview**: Run in DuckDB, return a small result sample + column names.
