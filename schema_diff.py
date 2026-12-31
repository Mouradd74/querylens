"""Compare versioned QueryLens schema exports."""

import json
from collections import Counter
from pathlib import Path


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("tables"), dict)
        or not isinstance(data.get("foreign_keys"), list)
    ):
        raise ValueError(f"{path} is not a version 1 QueryLens schema export")
    return data


def _changes(before: dict, after: dict) -> dict:
    return {
        "added": sorted(after.keys() - before.keys()),
        "removed": sorted(before.keys() - after.keys()),
        "changed": sorted(
            name for name in before.keys() & after.keys() if before[name] != after[name]
        ),
    }


def compare_exports(base: Path, head: Path) -> dict:
    before, after = _load(base), _load(head)
    tables = _changes(before["tables"], after["tables"])

    columns = {}
    for table in tables["changed"]:
        old = {column["name"]: column for column in before["tables"][table]}
        new = {column["name"]: column for column in after["tables"][table]}
        changes = _changes(old, new)
        columns[table] = {
            **changes,
            "details": {
                name: {"before": old[name], "after": new[name]}
                for name in changes["changed"]
            },
            "reordered": (
                [name for name in old if name in new]
                != [name for name in new if name in old]
            ),
        }

    def foreign_keys(export):
        return Counter(
            json.dumps(key, sort_keys=True) for key in export["foreign_keys"]
        )

    old_keys, new_keys = foreign_keys(before), foreign_keys(after)
    return {
        "tables": tables,
        "columns": columns,
        "foreign_keys": {
            "added": [json.loads(key) for key in sorted((new_keys - old_keys).elements())],
            "removed": [json.loads(key) for key in sorted((old_keys - new_keys).elements())],
        },
    }
