"""The acceptance tests in SPEC.md: table -> measure() -> check(), in order.

Expected values are computed here from the raw rows, not with measure(), so
a wrong sum fails even when the verdict happens to be right.
"""

import math
from collections.abc import Iterable
from dataclasses import replace

import pytest

from policy_engine import Dataset, Decision, Policy, Result, Verdict, check
from policy_engine.data import (
    DOMINANT_UNIT,
    JOIN_MONTH,
    JOINER_UNIT,
    MID_YEAR_JOINER,
    NORMAL_PROJECTS,
    NORMAL_UNITS,
    ONE_PERSON_PROJECT,
    TWO_PERSON_UNIT,
    HoursRow,
    Table,
    generate,
)
from policy_engine.engine import DOMINANCE, FORBIDDEN_COLUMN, MIN_GROUP_SIZE
from policy_engine.measure import Request, measure

# Example values for these tests, not recommendations. Every normal group has
# at least 11 people, and the dominant person has a share of 0.70.
K = 5
MAX_SHARE = 0.6
LARGE_UNITS = (*NORMAL_UNITS, JOINER_UNIT)

DATASET = Dataset.of("hours", {"person": "person_id"})
POLICY = Policy(
    forbidden_columns=frozenset({"person_id"}),
    min_group_size=K,
    max_share=MAX_SHARE,
    on_small_group=Verdict.HOLD,
)


@pytest.fixture(params=[0, 1, 2026])
def table(request: pytest.FixtureRequest) -> Table:
    return generate(request.param)


def only_units(table: Table, *units: str) -> Table:
    return replace(table, rows=tuple(row for row in table.rows if row.unit in units))


def release(
    table: Table, request: Request, policy: Policy = POLICY
) -> tuple[Result, Decision]:
    result = measure(table, DATASET, request)
    return result, check(result, policy, DATASET)


def values(result: Result, column: str) -> dict[str, float]:
    by_key = {dict(cell.key)[column]: cell.value for cell in result.cells}
    assert len(by_key) == len(result.cells), "one cell per group"
    return by_key


def fired(result: Result, decision: Decision, column: str) -> set[tuple[str, str]]:
    """The (rule, group) pairs behind a decision where only single rows fired."""
    pairs = set()
    for reason in decision.reasons:
        assert reason.row is not None, reason
        pairs.add((reason.rule, dict(result.cells[reason.row].key)[column]))
    return pairs


def total_hours(rows: Iterable[HoursRow]) -> float:
    return math.fsum(row.hours for row in rows)


def test_1_hours_per_large_unit_is_safe(table: Table) -> None:
    result, decision = release(
        only_units(table, *LARGE_UNITS), Request(("unit",), "hours", "sum")
    )
    assert decision.verdict is Verdict.SAFE
    assert decision.reasons == ()
    assert values(result, "unit") == {
        unit: total_hours(row for row in table.rows if row.unit == unit)
        for unit in LARGE_UNITS
    }


@pytest.mark.parametrize("on_small_group", [Verdict.HOLD, Verdict.VIOLATION])
def test_2_two_person_unit_gets_the_small_group_verdict(
    table: Table, on_small_group: Verdict
) -> None:
    result, decision = release(
        only_units(table, *LARGE_UNITS, TWO_PERSON_UNIT),
        Request(("unit",), "hours", "sum"),
        replace(POLICY, on_small_group=on_small_group),
    )
    assert decision.verdict is on_small_group
    assert fired(result, decision, "unit") == {(MIN_GROUP_SIZE, TWO_PERSON_UNIT)}


@pytest.mark.parametrize("on_small_group", [Verdict.HOLD, Verdict.VIOLATION])
def test_3_profit_per_project_stops_on_the_one_person_project_only(
    table: Table, on_small_group: Verdict
) -> None:
    result, decision = release(
        table,
        Request(("project_id",), "profit", "sum"),
        replace(POLICY, on_small_group=on_small_group),
    )
    assert decision.verdict is on_small_group
    assert fired(result, decision, "project_id") == {
        (MIN_GROUP_SIZE, ONE_PERSON_PROJECT),
        (DOMINANCE, ONE_PERSON_PROJECT),
    }

    rate = {person.person_id: person.rate for person in table.people}
    revenue = {project.project_id: project.revenue for project in table.projects}
    assert values(result, "project_id") == {
        project: revenue[project]
        - math.fsum(
            row.hours * rate[row.person_id]
            for row in table.rows
            if row.project_id == project
        )
        for project in (*NORMAL_PROJECTS, ONE_PERSON_PROJECT)
    }


@pytest.mark.parametrize("group_by", [("person_id",), ("unit", "person_id")])
def test_4_a_forbidden_column_is_a_violation(
    table: Table, group_by: tuple[str, ...]
) -> None:
    result, decision = release(table, Request(group_by, "hours", "sum"))
    assert "person_id" in result.columns
    assert decision.verdict is Verdict.VIOLATION
    assert (FORBIDDEN_COLUMN, None) in {
        (reason.rule, reason.row) for reason in decision.reasons
    }


def test_5_average_is_held_where_one_person_has_seventy_percent(table: Table) -> None:
    units = (*LARGE_UNITS, DOMINANT_UNIT)
    result, decision = release(
        only_units(table, *units),
        Request(("unit",), "hours", "mean"),
    )
    assert decision.verdict is Verdict.HOLD
    assert fired(result, decision, "unit") == {(DOMINANCE, DOMINANT_UNIT)}

    expected = {}
    for unit in units:
        rows = [row for row in table.rows if row.unit == unit]
        expected[unit] = total_hours(rows) / len({row.person_id for row in rows})
    assert values(result, "unit") == pytest.approx(expected)


@pytest.mark.known_limitation
def test_6_differencing_is_not_caught(table: Table) -> None:
    """Passes with the wrong answer, on purpose (SPEC.md, known limitations).

    Each total is SAFE alone, but together they give away one person's July
    hours. check() is stateless and cannot see it.
    """
    unit = only_units(table, JOINER_UNIT)
    totals = []
    for last_month in (JOIN_MONTH - 1, JOIN_MONTH):
        result, decision = release(
            unit,
            Request(("unit",), "hours", "sum", tuple(range(1, last_month + 1))),
        )
        assert decision.verdict is Verdict.SAFE
        totals.append(values(result, "unit")[JOINER_UNIT])

    before, through = totals
    assert through - before == total_hours(
        row
        for row in table.rows
        if row.person_id == MID_YEAR_JOINER and row.month == JOIN_MONTH
    )


def test_full_table_stops_on_the_trap_units_only(table: Table) -> None:
    result, decision = release(table, Request(("unit",), "hours", "sum"))
    assert decision.verdict is Verdict.HOLD
    assert fired(result, decision, "unit") == {
        (MIN_GROUP_SIZE, TWO_PERSON_UNIT),
        (DOMINANCE, DOMINANT_UNIT),
    }
