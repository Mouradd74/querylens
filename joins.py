"""Find the shortest declared join paths and turn them into SQL for review."""

from collections import deque
from dataclasses import dataclass

from schema import ForeignKey, Schema, identifier_key


@dataclass(frozen=True)
class Step:
    destination: str
    foreign_key: ForeignKey


Path = tuple[Step, ...]
MAX_PATHS = 5


@dataclass(frozen=True)
class JoinOptions:
    source: str
    target: str
    paths: tuple[Path, ...]
    more_paths: bool


def find_joins(schema: Schema, source: str, target: str) -> JoinOptions:
    names = {identifier_key(table): table for table in schema.tables}
    for name in (source, target):
        if identifier_key(name) not in names:
            raise ValueError(f"Unknown table {name!r}")
    source, target = (names[identifier_key(name)] for name in (source, target))
    if source == target:
        raise ValueError("Choose two distinct tables to plan a join.")

    neighbors: dict[str, list[Step]] = {table: [] for table in schema.tables}
    for fk in schema.foreign_keys:
        if fk.issue is None and fk.child != fk.parent:
            neighbors[fk.child].append(Step(fk.parent, fk))
            neighbors[fk.parent].append(Step(fk.child, fk))

    distance = {target: 0}
    queue = deque([target])
    while queue:
        table = queue.popleft()
        for step in neighbors[table]:
            if step.destination not in distance:
                distance[step.destination] = distance[table] + 1
                queue.append(step.destination)

    paths: list[Path] = []
    if source in distance:
        pending: list[tuple[str, Path]] = [(source, ())]
        while pending and len(paths) <= MAX_PATHS:
            table, path = pending.pop()
            if table == target:
                paths.append(path)
                continue
            for step in reversed(neighbors[table]):
                if distance[step.destination] == distance[table] - 1:
                    pending.append((step.destination, (*path, step)))

    return JoinOptions(source, target, tuple(paths[:MAX_PATHS]), len(paths) > MAX_PATHS)


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def render_sql(source: str, path: Path) -> str:
    lines = ["SELECT t0.*", f'FROM "main".{quote(source)} AS t0']
    current = source
    for index, step in enumerate(path, 1):
        here, there = f"t{index - 1}", f"t{index}"
        fk = step.foreign_key
        child, parent = (here, there) if current == fk.child else (there, here)
        predicates = []
        for source_column, target_column in fk.column_pairs:
            if target_column is None:
                raise ValueError("Join requires resolved foreign key columns.")
            predicates.append(f"{parent}.{quote(target_column)} = {child}.{quote(source_column)}")
        lines.append(f'JOIN "main".{quote(step.destination)} AS {there}')
        lines.append("  ON " + "\n  AND ".join(predicates))
        current = step.destination
    return "\n".join(lines) + ";"
