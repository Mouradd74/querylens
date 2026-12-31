"""Read a small, explicitly requested sample from one indexed table."""

import sqlite3

from joins import quote
from schema import Schema, identifier_key


def preview(
    db: sqlite3.Connection,
    schema: Schema,
    table: str,
    limit: int,
    columns: list[str] | None = None,
) -> dict:
    if not 1 <= limit <= 100:
        raise ValueError("Preview limit must be between 1 and 100.")
    name = next(
        (name for name in schema.tables if identifier_key(name) == identifier_key(table)),
        None,
    )
    if name is None:
        raise ValueError(f"Unknown table {table!r}")
    if columns:
        known = {
            identifier_key(column.name): column.name for column in schema.tables[name]
        }
        projection = []
        for column in columns:
            if identifier_key(column) not in known:
                raise ValueError(f"Unknown column {column!r} in table {name!r}")
            projection.append(quote(known[identifier_key(column)]))
        selected = ", ".join(projection)
    else:
        selected = "*"
    cursor = db.execute(f'SELECT {selected} FROM "main".{quote(name)} LIMIT ?', (limit,))
    rows = [
        [f"<BLOB: {len(value)} bytes>" if isinstance(value, bytes) else value for value in row]
        for row in cursor
    ]
    return {
        "table": name,
        "columns": [column[0] for column in cursor.description],
        "rows": rows,
    }
