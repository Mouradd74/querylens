# QueryLens

A database explorer in progress. The first milestone is a read-only SQLite schema inspector.

## Try it

Use Python 3.10+ with SQLite 3.37+. No packages or API key are required.

```sh
python3 querylens.py
```

The demo builds two tables in memory and prints their columns, declared types and primary key positions.

```text
customers
  id  INTEGER  [PK 1]
  name  TEXT
orders
  id  INTEGER  [PK 1]
  customer_id  INTEGER
  total_cents  INTEGER
```

To inspect an existing database, pass its path. QueryLens opens the file in read-only mode and queries schema metadata. It skips views, virtual tables and SQLite internal tables.

```sh
python3 querylens.py path/to/shop.db
python3 -m unittest -v
```

## Next milestone

Trace foreign keys so you can see how tables relate before writing a join.
