# QueryLens

A database explorer in progress. It inspects SQLite tables and their declared relationships in read-only mode.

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

## Next milestone

Find a path between two tables and generate a join to review.
