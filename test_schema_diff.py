import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from schema_diff import compare_exports


class ExportDiffTests(unittest.TestCase):
    def test_compares_tables_and_constraints_without_counting_key_order(self):
        with TemporaryDirectory() as folder:
            base = Path(folder) / "base.json"
            head = Path(folder) / "head.json"
            base.write_text(json.dumps({
                "version": 1,
                "tables": {"old": [], "people": [{"name": "id"}]},
                "foreign_keys": [{"child": "people", "parent": "old"}],
            }))
            head.write_text(json.dumps({
                "version": 1,
                "tables": {"new": [], "people": [{"name": "id"}, {"name": "group_id"}]},
                "foreign_keys": [
                    {"parent": "old", "child": "people"},
                    {"child": "people", "parent": "new"},
                ],
            }))
            self.assertEqual(compare_exports(base, head), {
                "tables": {"added": ["new"], "removed": ["old"], "changed": ["people"]},
                "columns": {"people": {"added": ["group_id"], "removed": [], "changed": [], "details": {}, "reordered": False}},
                "foreign_keys": {"added": [{"child": "people", "parent": "new"}], "removed": []},
            })


    def test_distinguishes_type_changes_from_column_moves(self):
        with TemporaryDirectory() as folder:
            base = Path(folder) / "base.json"
            head = Path(folder) / "head.json"
            original = {"name": "a", "declared_type": "TEXT"}
            updated = {"name": "a", "declared_type": "INTEGER"}
            for file, columns in [(base, [original, {"name": "b"}]), (head, [{"name": "b"}, updated])]:
                file.write_text(json.dumps({
                    "version": 1, "tables": {"sample": columns}, "foreign_keys": [],
                }))
            result = compare_exports(base, head)["columns"]["sample"]
            self.assertTrue(result["reordered"])
            self.assertEqual(result["details"], {"a": {"before": original, "after": updated}})

    def test_summary_names_the_changed_column_and_foreign_key_pair(self):
        from schema_diff import summarize

        diff = {
            "tables": {"added": [], "removed": [], "changed": ["orders"]},
            "columns": {"orders": {
                "added": ["owner"], "removed": [], "changed": [], "reordered": False,
            }},
            "foreign_keys": {"added": [
                {"child": "orders", "parent": "customers", "column_pairs": [["owner", "id"]]},
            ], "removed": []},
        }
        self.assertEqual(summarize(diff), "\n".join([
            "Changed table 'orders'",
            "  Added column 'owner'",
            "Added foreign key 'orders' -> 'customers' ('owner' -> 'id')",
        ]))
