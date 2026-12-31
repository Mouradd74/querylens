import sqlite3
import unittest
from contextlib import closing

from preview import preview
from schema import read_schema


class PreviewTests(unittest.TestCase):
    def test_limits_the_sample_and_describes_blobs(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute('CREATE TABLE "scan"" data" (image BLOB, note TEXT)')
            db.executemany('INSERT INTO "scan"" data" VALUES (?, ?)', [(b"abc", None)] * 2)
            schema = read_schema(db)
            sample = preview(db, schema, 'SCAN" DATA', 1)
            self.assertEqual(sample["columns"], ["image", "note"])
            self.assertEqual(sample["rows"], [["<BLOB: 3 bytes>", None]])
            with self.assertRaises(ValueError):
                preview(db, schema, 'SCAN" DATA', -1)
