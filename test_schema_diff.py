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
                "foreign_keys": {"added": [{"child": "people", "parent": "new"}], "removed": []},
            })
