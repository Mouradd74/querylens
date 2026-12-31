"""Export a schema as a Graphviz diagram."""

import json

from schema import Schema


def render_dot(schema: Schema) -> str:
    nodes = {table: f"t{index}" for index, table in enumerate(schema.tables)}
    lines = ["digraph schema {", "  rankdir=LR;", "  node [shape=box];"]
    for table, node in nodes.items():
        lines.append(f"  {node} [label={json.dumps(table, ensure_ascii=False)}];")

    for foreign_key in schema.foreign_keys:
        if foreign_key.issue:
            continue
        label = ", ".join(
            f"{source} → {target}" for source, target in foreign_key.column_pairs
        )
        child = nodes[foreign_key.child]
        parent = nodes[foreign_key.parent]
        lines.append(f"  {child} -> {parent} [label={json.dumps(label, ensure_ascii=False)}];")
    return "\n".join([*lines, "}"])
