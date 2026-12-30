"""Check how often ask.py gets the right answer.

Each test question has a SQL query I wrote by hand. The LLM's result counts
as correct if it holds the same values (column names and row order are ignored,
numbers are rounded to 1 decimal).

Usage:
    python scripts/eval_ask.py
"""
import anthropic
import psycopg

from ask import DB_URL, answer, run_sql

TESTS = [
    ("How many seconds of data are there?",
     "SELECT count(*) FROM downloads_clean"),
    ("How many different recordings are there?",
     "SELECT count(DISTINCT trace) FROM downloads_clean"),
    ("What is the average download speed in Mbit/s while driving and while static?",
     "SELECT mobility, avg(dl_mbit) FROM downloads_clean GROUP BY mobility"),
    ("What is the median download speed on 5G and not on 5G?",
     "SELECT is_5g, percentile_cont(0.5) WITHIN GROUP (ORDER BY dl_mbit) "
     "FROM downloads_clean GROUP BY is_5g"),
    ("What percentage of seconds have a download speed below 5 Mbit/s?",
     "SELECT 100.0 * avg((dl_mbit < 5)::int) FROM downloads_clean"),
    ("Which recording has the lowest average download speed?",
     "SELECT trace FROM downloads_clean GROUP BY trace ORDER BY avg(dl_mbit) LIMIT 1"),
    ("What is the strongest signal strength (rsrp) measured?",
     "SELECT max(rsrp) FROM downloads_clean"),
    ("How many seconds were recorded on 5G while driving?",
     "SELECT count(*) FROM downloads_clean WHERE is_5g = 1 AND mobility = 'Driving'"),
]


def normalise(df):
    """Turn a result into a sorted list of rows, so it can be compared."""
    def cell(v):
        try:
            return round(float(v), 1)
        except (TypeError, ValueError):
            return str(v)
    # cells are sorted inside each row too, so column order does not matter
    return sorted(tuple(sorted((cell(v) for v in row), key=str)) for row in df.itertuples(index=False))


def main():
    client = anthropic.Anthropic()
    correct = 0
    with psycopg.connect(DB_URL, autocommit=True) as conn:
        for question, reference_sql in TESTS:
            expected = normalise(run_sql(conn, reference_sql))
            try:
                sql, df = answer(question, conn, client)
                ok = normalise(df) == expected
            except Exception as e:  # a crash counts as a wrong answer
                sql, ok = f"ERROR: {e}", False
            correct += ok
            print(f"[{'OK ' if ok else 'BAD'}] {question}")
            if not ok:
                print(f"      LLM query: {sql}")
    print(f"\n{correct}/{len(TESTS)} correct")


if __name__ == "__main__":
    main()
