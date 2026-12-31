"""Read a small, explicitly requested sample from one indexed table."""

import sqlite3

from schema import Schema, identifier_key


def preview(
    db: sqlite3.Connection, schema: Schema, table: str, limit: int
) -> dict:
    if not 1 <= limit <= 100:
        raise ValueError("Preview limit must be between 1 and 100.")
    name = next(
        (name for name in schema.tables if identifier_key(name) == identifier_key(table)),
        None,
    )
    if name is None:
        raise ValueError(f"Unknown table {table!r}")
    quoted = '"' + name.replace('"', '""') + '"'
    cursor = db.execute(f'SELECT * FROM "main".{quoted} LIMIT ?', (limit,))
    rows = [
        [f"<BLOB: {len(value)} bytes>" if isinstance(value, bytes) else value for value in row]
        for row in cursor
    ]
    return {
        "table": name,
        "columns": [column[0] for column in cursor.description],
        "rows": rows,
    }
