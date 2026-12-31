# QueryLens

A database explorer in progress. It inspects SQLite schemas and helps you write joins when you know the tables you need but haven't seen how they connect.

## Try it

Use Python 3.10+ with SQLite 3.37+. No packages or API key are required.

```sh
python3 querylens.py
```

The demo builds three tables in memory and prints their columns, declared types and primary key positions.

```text
customers
  id  INTEGER  [PK 1]
  name  TEXT
orders
  id  INTEGER  [PK 1]
  customer_id  INTEGER
  total_cents  INTEGER
shipments
  id  INTEGER  [PK 1]
  order_id  INTEGER
```

To inspect an existing database, pass its path. QueryLens opens the file in read-only mode and queries schema metadata. It skips views, virtual tables and SQLite internal tables.

```sh
python3 querylens.py path/to/shop.db
python3 -m unittest -v
```

## See table relationships

```sh
python3 querylens.py --relationships
python3 querylens.py path/to/shop.db --relationships
```

Each line lists a foreign key from the child table to its parent. Columns in a composite key stay together in declaration order. References with omitted target columns are resolved using the parent's primary key order. Unavailable targets are marked in the output.

## Plan a join

```sh
python3 querylens.py --join shipments customers
python3 querylens.py path/to/shop.db --join shipments customers
```

The demo follows `shipments → orders → customers` and prints this SQL for review.

```sql
SELECT t0.*
FROM "main"."shipments" AS t0
JOIN "main"."orders" AS t1
  ON t1."id" = t0."order_id"
JOIN "main"."customers" AS t2
  ON t2."id" = t1."customer_id";
```

QueryLens displays up to five equally short paths. Two foreign keys between the same tables can represent different relationships, such as billing and shipping addresses. Check the `ON` conditions before choosing. An unknown table name or a missing path returns a nonzero exit status.

## Export a schema diagram

```sh
python3 querylens.py --diagram > schema.dot
dot -Tsvg schema.dot -o schema.svg
```

QueryLens exports Graphviz DOT. Install Graphviz only if you want to render the file locally. Each table is a node and each resolved foreign key is an arrow labeled with its column pairs. Use `--relationships` to see unresolved references.

## Preview a table

```sh
python3 querylens.py --preview customers --limit 2 --column name
python3 querylens.py path/to/shop.db --preview customers --limit 10
```

Repeat `--column` to select fields in the order you want. Preview prints local row values as JSON and represents blobs by their sizes. Use it only for tables you intend to inspect. The default is 10 rows, with a maximum of 100. Samples have no guaranteed order. Schema inspection, diagrams and join planning still use metadata.

## Export metadata for another tool

```sh
python3 querylens.py path/to/shop.db --schema-json > schema.json
```

Version 1 includes a map of table names to columns and an array of foreign keys. Each foreign key includes its child, parent, ordered column pairs and any resolution issue. Column key positions are one-based. A value of zero means the column is outside the primary key. The export contains schema metadata.

Compare two exports after a migration.

```sh
python3 querylens.py --compare-schema before.json after.json --summary
```

Omit `--summary` to get JSON with the complete comparison data. The comparison lists added, removed and changed tables and shows foreign key additions and removals. For changed tables, the report lists added, removed and modified columns, includes before and after metadata for modified columns, and flags when surviving columns changed order. This compares the metadata QueryLens exports. Indexes, defaults and check constraints are outside that export.

## How it works

| Module | Responsibility |
| --- | --- |
| `querylens.py` | Open databases, handle CLI arguments and present results |
| `schema.py` | Read SQLite metadata and resolve declared foreign key columns |
| `preview.py` | Read an explicitly requested table sample |
| `diagram.py` | Write a Graphviz diagram from the same schema metadata |
| `joins.py` | Find shortest paths and render SQL with quoted identifiers and table aliases |

Each resolvable foreign key can be followed in either direction. Breadth-first search counts the minimum number of joins from the destination. The planner then follows paths that get one step closer at a time, which prevents cycles and lets it stop after finding enough alternatives. A composite foreign key contributes one graph edge and produces an equality predicate for each column pair.

## Limits

The planner uses declared foreign keys between distinct tables in the main SQLite schema. It does not infer undeclared relationships, validate constraint enforcement, or inspect row counts. Generated SQL uses inner joins and projects the first table’s columns. Joins can filter rows or produce repeated rows depending on the relationship and the data. QueryLens prints the SQL for review before you run it.

## Tests

```sh
python3 -m unittest -v
```

Tests cover read-only opening, missing files, composite keys, quoted identifiers, cycles, disconnected tables and ambiguous relationships. The suite also executes one generated join against an in-memory database to verify its predicates.

## Next milestone

Review new schema changes with a baseline export in CI. Pass `--fail-on-change` to `--compare-schema` to exit with status 1 when a difference is found, while still printing the report. An unchanged comparison exits with status 0. Natural-language suggestions are a later milestone.

GitHub Actions runs the tests and CLI demo on Python 3.10 and 3.13. The CI database is the same in-memory demo used by the local commands.
