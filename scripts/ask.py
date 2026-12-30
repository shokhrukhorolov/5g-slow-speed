"""Ask a question about the 5G data in plain English.

An LLM turns the question into SQL, Python checks that the SQL only reads data,
then runs it on PostgreSQL. If the query fails, the error goes back to the LLM
once so it can fix its own query.

Usage:
    export ANTHROPIC_API_KEY=...
    python scripts/ask.py "Which recording had the lowest average download speed?"
"""
import os
import re
import sys

import anthropic
import pandas as pd
import psycopg

DB_URL = os.environ.get("DATABASE_URL", "postgresql://postgres@localhost:5432/telecom")
MODEL = "claude-haiku-5-5"
TABLE = "downloads_clean"
MAX_TRIES = 2

# what the columns mean, so the LLM knows the units
NOTES = """
- one row = one second of one recording (trace)
- mobility: 'Static' (parked phone) or 'Driving'
- is_5g: 1 if the phone was on 5G in that second, else 0
- rsrp: signal strength in dBm, closer to 0 = stronger
- rsrq: signal quality in dB, snr: signal to noise in dB, cqi: channel quality 0-15
- phone_speed_kmh: how fast the phone was moving
- dl_mbit: download speed in Mbit/s
"""

FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|grant|copy)\b", re.I)


def get_schema(conn):
    """Read the column names and types of the table from PostgreSQL."""
    rows = conn.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = %s ORDER BY ordinal_position",
        (TABLE,),
    ).fetchall()
    return "\n".join(f"- {name} ({dtype})" for name, dtype in rows)


def build_prompt(question, schema):
    return f"""You write PostgreSQL queries for one table called {TABLE}.

Columns:
{schema}

What they mean:
{NOTES}
Rules:
- Write exactly one SELECT query, nothing else.
- Round decimals to 2 places.
- Add LIMIT 50 if the result could have many rows.
- Reply with only the SQL, no explanation and no markdown.

Question: {question}"""


def ask_llm(client, messages):
    reply = client.messages.create(model=MODEL, max_tokens=500, messages=messages)
    sql = reply.content[0].text.strip()
    return sql.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()


def is_safe(sql):
    """Allow a single read-only query only."""
    body = sql.strip().rstrip(";")
    if ";" in body:
        return False
    if not re.match(r"^\s*(select|with)\b", body, re.I):
        return False
    return not FORBIDDEN.search(body)


def run_sql(conn, sql):
    # read-only transaction: even if a bad query got past is_safe, it cannot change data
    with conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        cur = conn.execute(sql)
        columns = [c.name for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)


def answer(question, conn, client):
    """Return (sql, result table). Raises if no working query after MAX_TRIES."""
    messages = [{"role": "user", "content": build_prompt(question, get_schema(conn))}]
    for attempt in range(MAX_TRIES):
        sql = ask_llm(client, messages)
        if not is_safe(sql):
            raise ValueError(f"Blocked a query that is not a single SELECT:\n{sql}")
        try:
            return sql, run_sql(conn, sql)
        except psycopg.Error as e:
            # give the error back so the LLM can correct its query
            messages += [
                {"role": "assistant", "content": sql},
                {"role": "user", "content": f"That query failed with: {e}\nReply with a fixed query only."},
            ]
    raise RuntimeError(f"No working query after {MAX_TRIES} tries. Last one:\n{sql}")


def main():
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python scripts/ask.py "your question"')
    question = " ".join(sys.argv[1:])
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    with psycopg.connect(DB_URL, autocommit=True) as conn:
        sql, df = answer(question, conn, client)
    print(f"SQL:\n{sql}\n")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
