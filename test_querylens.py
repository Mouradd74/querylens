import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from querylens import inspect


class SchemaTests(unittest.TestCase):
    def test_quoted_names_and_composite_key(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "shop #1.db"
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    CREATE TABLE "user's cart" (
                        item TEXT, owner INTEGER, PRIMARY KEY (owner, item)
                    );
                    INSERT INTO "user's cart" VALUES ('private item', 2);
                """)
            self.assertEqual(inspect(path), [
                "user's cart",
                "  item  TEXT  [PK 2]",
                "  owner  INTEGER  [PK 1]",
            ])

    def test_missing_database_is_not_created(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "missing.db"
            with self.assertRaises(sqlite3.OperationalError):
                inspect(path)
            self.assertFalse(path.exists())

    def test_foreign_keys_preserve_composite_order_and_show_missing_targets(self):
        from querylens import describe_relationships
        from schema import read_schema

        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE Parent (region TEXT, id INTEGER, PRIMARY KEY (id, region));
                CREATE TABLE child (
                    parent_id INTEGER, region TEXT, other INTEGER REFERENCES missing(id),
                    FOREIGN KEY (parent_id, region) REFERENCES parent
                );
            """)
            relationships = describe_relationships(read_schema(db))
            self.assertEqual(len(relationships), 2)
            self.assertIn("child (parent_id, region) -> Parent (id, region)", relationships)
            self.assertIn(
                "child (other) -> missing (id) [referenced table unavailable]",
                relationships,
            )
