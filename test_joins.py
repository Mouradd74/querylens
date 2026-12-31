import sqlite3
import unittest
from contextlib import closing

from joins import MAX_PATHS, find_joins, render_sql
from schema import read_schema


class JoinTests(unittest.TestCase):
    def test_reverse_multihop_join_uses_both_parts_of_composite_key(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript('''
                CREATE TABLE "account ""region""" (
                    id INTEGER, region TEXT, PRIMARY KEY (id, region)
                );
                CREATE TABLE orders (
                    id INTEGER PRIMARY KEY, owner INTEGER, region TEXT,
                    FOREIGN KEY (owner, region) REFERENCES "account ""region"""
                );
                CREATE TABLE shipments (
                    id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id)
                );
                INSERT INTO "account ""region""" VALUES (7, 'EU'), (7, 'US');
                INSERT INTO orders VALUES (1, 7, 'EU');
                INSERT INTO shipments VALUES (1, 1);
            ''')
            options = find_joins(read_schema(db), 'ACCOUNT "REGION"', "shipments")
            self.assertEqual(len(options.paths), 1)
            path = options.paths[0]
            self.assertEqual([step.destination for step in path], ["orders", "shipments"])
            self.assertEqual(db.execute(render_sql(options.source, path)).fetchall(), [(7, "EU")])

    def test_parallel_foreign_keys_remain_distinct_and_output_is_bounded(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE people (id INTEGER PRIMARY KEY)")
            columns = ", ".join(
                f"person_{n} INTEGER REFERENCES people(id)" for n in range(MAX_PATHS + 1)
            )
            db.execute(f"CREATE TABLE messages ({columns})")
            options = find_joins(read_schema(db), "messages", "people")
            sql = {render_sql(options.source, path) for path in options.paths}
            self.assertEqual(len(sql), MAX_PATHS)
            self.assertTrue(options.more_paths)

    def test_direct_path_wins_in_cycle_and_disconnected_target_has_no_path(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE a (id INTEGER PRIMARY KEY, b_id REFERENCES b(id));
                CREATE TABLE b (id INTEGER PRIMARY KEY, c_id REFERENCES c(id));
                CREATE TABLE c (id INTEGER PRIMARY KEY, a_id REFERENCES a(id));
                CREATE TABLE unrelated (id INTEGER PRIMARY KEY);
            """)
            schema = read_schema(db)
            options = find_joins(schema, "a", "c")
            self.assertEqual(len(options.paths), 1)
            self.assertEqual(len(options.paths[0]), 1)
            self.assertEqual(find_joins(schema, "a", "unrelated").paths, ())
            with self.assertRaisesRegex(ValueError, "Unknown table"):
                find_joins(schema, "a", "missing")
