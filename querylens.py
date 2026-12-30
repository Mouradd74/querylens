"""Inspect a SQLite schema without reading application rows."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def describe(db: sqlite3.Connection) -> list[str]:
    tables = db.execute(
        """SELECT name FROM pragma_table_list
           WHERE schema = 'main' AND type = 'table'
             AND name NOT GLOB 'sqlite_*'
           ORDER BY name"""
    )
    lines = []
    for (table,) in tables:
        lines.append(table)
        columns = db.execute(
            """SELECT name, type, pk FROM pragma_table_xinfo(?, 'main')
               ORDER BY cid""",
            (table,),
        )
        for name, declared_type, key_position in columns:
            key = f"  [PK {key_position}]" if key_position else ""
            lines.append(f"  {name}  {declared_type or '(untyped)'}{key}")
    return lines


def inspect(path: Path) -> list[str]:
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        return describe(db)


def demo() -> list[str]:
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(id),
                total_cents INTEGER
            );
        """)
        return describe(db)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", nargs="?", type=Path, help="SQLite file")
    args = parser.parse_args()
    try:
        lines = inspect(args.database) if args.database else demo()
    except (OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print("\n".join(lines) or "No user tables found.")


if __name__ == "__main__":
    main()
