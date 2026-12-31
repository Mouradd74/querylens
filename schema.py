"""SQLite schema metadata used by the inspector and join planner."""

import sqlite3
from dataclasses import dataclass
from itertools import groupby


@dataclass(frozen=True)
class Column:
    name: str
    declared_type: str
    key_position: int


@dataclass(frozen=True)
class ForeignKey:
    child: str
    parent: str
    column_pairs: tuple[tuple[str, str | None], ...]
    issue: str | None = None


@dataclass(frozen=True)
class Schema:
    tables: dict[str, tuple[Column, ...]]
    foreign_keys: tuple[ForeignKey, ...]


# SQLite only folds ASCII characters when comparing identifiers.
_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def identifier_key(name: str) -> str:
    return name.translate(_ASCII_LOWER)


def read_schema(db: sqlite3.Connection) -> Schema:
    names = db.execute(
        """SELECT name FROM pragma_table_list
           WHERE schema = 'main' AND type = 'table'
             AND name NOT GLOB 'sqlite_*'
           ORDER BY name"""
    )
    tables = {
        name: tuple(
            Column(*row)
            for row in db.execute(
                """SELECT name, type, pk FROM pragma_table_xinfo(?, 'main')
                   ORDER BY cid""",
                (name,),
            )
        )
        for (name,) in names
    }

    names_by_key = {identifier_key(name): name for name in tables}
    foreign_keys = []
    for child in tables:
        rows = db.execute(
            """SELECT id, "table", "from", "to"
               FROM pragma_foreign_key_list(?, 'main') ORDER BY id, seq""",
            (child,),
        )
        for _, group in groupby(rows, key=lambda row: row[0]):
            definition = list(group)
            named_parent = definition[0][1]
            parent = names_by_key.get(identifier_key(named_parent))
            pairs = tuple((source, target) for _, _, source, target in definition)
            if parent is None:
                foreign_keys.append(
                    ForeignKey(child, named_parent, pairs, "referenced table unavailable")
                )
                continue

            columns = tables[parent]
            keys = sorted(
                (column for column in columns if column.key_position),
                key=lambda column: column.key_position,
            )
            if all(target is None for _, target in pairs) and len(keys) == len(pairs):
                pairs = tuple(
                    (source, key.name) for (source, _), key in zip(pairs, keys)
                )
            column_names = {identifier_key(column.name) for column in columns}
            issue = (
                "referenced columns unavailable"
                if any(
                    target is None or identifier_key(target) not in column_names
                    for _, target in pairs
                )
                else None
            )
            foreign_keys.append(ForeignKey(child, parent, pairs, issue))

    return Schema(tables, tuple(foreign_keys))
