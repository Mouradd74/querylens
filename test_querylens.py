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
