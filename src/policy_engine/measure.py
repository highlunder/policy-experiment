"""Owner-side aggregation: the owner's data, Dataset and a request -> Result.

The analysis says only *what* to aggregate: group-by columns, a measure and
a statistic. This module runs next to the data and computes each cell's
value and its contributions per protected entity type, so the engine never
takes ``n`` or a share from the analysis (SPEC.md, "Who provides what").

Measures over the hours table:

- ``hours``: a row's hours; ``sum`` or ``mean`` (mean over rows).
- ``cost``: hours times the person's rate; ``sum`` or ``mean``.
- ``profit``: per project only; revenue minus the cost in the cell. The
  contributions are each person's cost; revenue belongs to the project and
  to no protected entity (SPEC.md, "Profit per project").
- ``people``: distinct people in the cell; ``count``, one part per id.
- ``rows``: rows in the cell; ``count``, one part per row per id.

Contributions are keyed by the id columns the Dataset declares, so a
declaration naming a column the rows do not have fails before any cell is
built.
"""

from collections import defaultdict
from dataclasses import dataclass, fields

from policy_engine.data import HoursRow, Table
from policy_engine.types import Cell, Dataset, Result, Stat

STATS_BY_MEASURE: dict[str, frozenset[str]] = {
    "hours": frozenset({"sum", "mean"}),
    "cost": frozenset({"sum", "mean"}),
    "profit": frozenset({"sum"}),
    "people": frozenset({"count"}),
    "rows": frozenset({"count"}),
}
ROW_COLUMNS: frozenset[str] = frozenset(field.name for field in fields(HoursRow))


@dataclass(frozen=True)
class Request:
    """What the analysis asks for. Nothing in it is trusted for n or shares."""

    group_by: tuple[str, ...]
    measure: str
    stat: Stat
    months: tuple[int, ...] | None = None


def _validate(request: Request, dataset: Dataset) -> None:
    allowed = STATS_BY_MEASURE.get(request.measure)
    if allowed is None:
        raise ValueError(f"unknown measure {request.measure!r}")
    if request.stat not in allowed:
        raise ValueError(
            f"{request.measure} supports {sorted(allowed)}, not {request.stat!r}"
        )
    unknown = sorted(set(request.group_by) - ROW_COLUMNS)
    if unknown:
        raise ValueError(f"rows have no column {unknown}")
    if request.measure == "profit" and request.group_by != ("project_id",):
        raise ValueError("profit is only defined per project: group_by=('project_id',)")
    missing = sorted(
        column for _, column in dataset.protected_entities if column not in ROW_COLUMNS
    )
    if missing:
        raise ValueError(f"rows have no id column {missing}")


def _text(row: HoursRow, column: str) -> str:
    value = getattr(row, column)
    return f"{value:02d}" if column == "month" else str(value)


def measure(table: Table, dataset: Dataset, request: Request) -> Result:
    _validate(request, dataset)
    rate = {person.person_id: person.rate for person in table.people}
    revenue = {project.project_id: project.revenue for project in table.projects}

    groups: defaultdict[tuple[tuple[str, str], ...], list[HoursRow]] = defaultdict(list)
    for row in table.rows:
        if request.months is None or row.month in request.months:
            key = tuple((column, _text(row, column)) for column in request.group_by)
            groups[key].append(row)

    cells: list[Cell] = []
    for key, rows in sorted(groups.items()):
        parts: dict[str, defaultdict[str, float]] = {
            entity: defaultdict(float) for entity, _ in dataset.protected_entities
        }
        total = 0.0
        for row in rows:
            if request.measure == "people":
                amount = 1.0
            elif request.measure == "rows":
                amount = 1.0
            elif request.measure == "hours":
                amount = row.hours
            else:  # cost, and the cost side of profit
                amount = row.hours * rate[row.person_id]
            total += amount
            for entity, column in dataset.protected_entities:
                ident = _text(row, column)
                if request.measure == "people":
                    parts[entity][ident] = 1.0
                else:
                    parts[entity][ident] += amount

        if request.measure == "people":
            value = float(len({row.person_id for row in rows}))
        elif request.measure == "profit":
            value = revenue[dict(key)["project_id"]] - total
        elif request.stat == "mean":
            value = total / len(rows)
        else:
            value = total
        cells.append(
            Cell.of(
                dict(key),
                value,
                request.stat,
                {entity: dict(ids) for entity, ids in parts.items()},
            )
        )
    return Result(columns=(*request.group_by, request.measure), cells=tuple(cells))
