"""Inspect a SQLite schema and optionally preview a small table sample."""

import argparse
import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from diagram import render_dot
from joins import find_joins, render_sql
from preview import preview
from schema import Schema, read_schema
from schema_diff import compare_exports, has_changes, summarize


def describe_schema(schema: Schema) -> list[str]:
    lines = []
    for table, columns in schema.tables.items():
        lines.append(table)
        for column in columns:
            key = f"  [PK {column.key_position}]" if column.key_position else ""
            lines.append(f"  {column.name}  {column.declared_type or '(untyped)'}{key}")
    return lines


def describe(db: sqlite3.Connection) -> list[str]:
    return describe_schema(read_schema(db))


def describe_relationships(schema: Schema) -> list[str]:
    lines = []
    for fk in schema.foreign_keys:
        source = ", ".join(column for column, _ in fk.column_pairs)
        target = ", ".join(column or "PRIMARY KEY" for _, column in fk.column_pairs)
        suffix = f" [{fk.issue}]" if fk.issue else ""
        lines.append(f"{fk.child} ({source}) -> {fk.parent} ({target}){suffix}")
    return lines


@contextmanager
def open_database(path: Path | None):
    if path is not None:
        uri = path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute("PRAGMA query_only = ON")
            db.execute("BEGIN")
            yield db
        return

    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(id),
                total_cents INTEGER
            );
            CREATE TABLE shipments (
                id INTEGER PRIMARY KEY,
                order_id INTEGER REFERENCES orders(id)
            );
            INSERT INTO customers VALUES (1, 'Alex'), (2, 'Sam');
        """)
        yield db


def inspect(path: Path) -> list[str]:
    with open_database(path) as db:
        return describe(db)


def demo() -> list[str]:
    with open_database(None) as db:
        return describe(db)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", nargs="?", type=Path, help="SQLite file")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compare-schema", nargs=2, type=Path, metavar=("BASE", "HEAD"),
                      help="compare two QueryLens JSON exports")
    mode.add_argument("--schema-json", action="store_true", help="export schema metadata as JSON")
    mode.add_argument("--diagram", action="store_true", help="export Graphviz DOT")
    mode.add_argument("--relationships", action="store_true",
                      help="list declared foreign keys")
    mode.add_argument("--join", nargs=2, metavar=("FROM", "TO"),
                      help="show SQL for the shortest foreign key paths")
    mode.add_argument("--preview", metavar="TABLE", help="read a small sample as JSON")
    parser.add_argument("--limit", type=int, help="preview row limit (default 10)")
    parser.add_argument("--column", action="append", help="column to preview (repeatable)")
    parser.add_argument("--summary", action="store_true", help="print a plain-text migration summary")
    parser.add_argument("--fail-on-change", action="store_true",
                        help="exit 1 when two schema exports differ")
    args = parser.parse_args()
    if args.fail_on_change and not args.compare_schema:
        parser.error("--fail-on-change requires --compare-schema")
    if args.summary and not args.compare_schema:
        parser.error("--summary requires --compare-schema")
    if args.preview is None and (args.limit is not None or args.column):
        parser.error("--limit and --column require --preview")
    if args.compare_schema and args.database:
        parser.error("--compare-schema expects two JSON exports without a database path")
    try:
        if args.compare_schema:
            diff = compare_exports(*args.compare_schema)
            print(summarize(diff) if args.summary else json.dumps(diff, indent=2))
            if args.fail_on_change and has_changes(diff):
                parser.exit(1)
            return
        with open_database(args.database) as db:
            schema = read_schema(db)
            if args.preview is not None:
                limit = 10 if args.limit is None else args.limit
                print(json.dumps(preview(db, schema, args.preview, limit, args.column), indent=2))
                return
        if args.schema_json:
            print(json.dumps({"version": 1, **asdict(schema)}, indent=2))
            return
        if args.diagram:
            print(render_dot(schema))
            return
        if args.relationships:
            print("\n".join(describe_relationships(schema)) or "No foreign keys found.")
            return
        if args.join:
            options = find_joins(schema, *args.join)
            if not options.paths:
                parser.exit(1, f"No declared join path between {options.source!r} and {options.target!r}.\n")
            if len(options.paths) > 1:
                print("Multiple shortest paths. Review the join predicates before choosing one.")
            for index, path in enumerate(options.paths, 1):
                route = " -> ".join([options.source, *(step.destination for step in path)])
                print(f"\nPath {index}  {route}\n{render_sql(options.source, path)}")
            if options.more_paths:
                print("\nAdditional shortest paths omitted.")
            return
        lines = describe_schema(schema)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))
    print("\n".join(lines) or "No user tables found.")


if __name__ == "__main__":
    main()
