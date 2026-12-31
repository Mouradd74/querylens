import sqlite3
import unittest
from contextlib import closing

from diagram import render_dot
from schema import read_schema


class DiagramTests(unittest.TestCase):
    def test_quotes_names_and_keeps_composite_columns_on_one_edge(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript('''
                CREATE TABLE "a""b" (x, y, PRIMARY KEY (x, y));
                CREATE TABLE child (
                    p, q, broken REFERENCES missing,
                    FOREIGN KEY (p, q) REFERENCES "a""b"
                );
            ''')
            output = render_dot(read_schema(db))

        self.assertIn(r't0 [label="a\"b"];', output)
        self.assertIn('t1 -> t0 [label="p → x, q → y"];', output)
        self.assertNotIn("missing", output)
