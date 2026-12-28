"""Day 2: Execute all analytical SQL queries from sql/queries.sql and save results.

Runs every query block against ``data/db/bluestock_mf.db``, prints formatted
tables to the terminal, and saves a Markdown summary to
``reports/day2_sql_results.md``.
"""

from pathlib import Path
import re
import pandas as pd
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
QUERIES_PATH = PROJECT_ROOT / "sql" / "queries.sql"
OUTPUT_PATH = PROJECT_ROOT / "reports" / "day2_sql_results.md"


def parse_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split sql/queries.sql into (title, sql) pairs using '-- Q#' headers."""
    pattern = re.compile(r"--\s*(Q\d+:[^\n]+)")
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []

    for i, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        body = sql_text[start:end]
        # Strip comment-only separator lines and trailing semicolons
        sql_lines = [
            line for line in body.splitlines() if not line.strip().startswith("--")
        ]
        statement = "\n".join(sql_lines).strip().rstrip(";").strip()
        if statement:
            queries.append((title, statement))
    return queries


def _df_to_markdown(df: pd.DataFrame, max_rows: int = 20) -> str:
    """Render a DataFrame as a GitHub-flavored Markdown table without extra deps."""
    shown = df.head(max_rows)
    headers = [str(c) for c in shown.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in shown.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    if len(df) > max_rows:
        lines.append(f"\n*Showing top {max_rows} of {len(df)} rows.*")
    return "\n".join(lines)


def main() -> None:
    """Run all queries in sql/queries.sql and export Markdown results."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run load_database.py first."
        )

    engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")
    sql_text = QUERIES_PATH.read_text(encoding="utf-8")
    queries = parse_queries(sql_text)

    md_sections = [
        "# Day 2: SQL Query Results",
        "",
        f"Executed **{len(queries)}** analytical queries from `sql/queries.sql` "
        f"against `data/db/bluestock_mf.db`.",
        "",
    ]

    with engine.connect() as conn:
        for title, statement in queries:
            df = pd.read_sql_query(text(statement), conn)
            print("\n" + "=" * 75)
            print(f"{title} ({len(df)} rows)")
            print("=" * 75)
            print(df.head(15).to_string(index=False))

            md_sections.append(f"## {title}")
            md_sections.append(f"*Rows returned: {len(df)}*")
            md_sections.append("")
            md_sections.append(_df_to_markdown(df, max_rows=20))
            md_sections.append("")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text("\n".join(md_sections) + "\n", encoding="utf-8")
    print(f"\nSaved SQL query results to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
