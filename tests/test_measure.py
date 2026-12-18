"""The owner-side aggregation on the generator's traps.

These check that measure() computes value, n and the shares from the data,
not that the engine judges them; the six acceptance tests are step 3.
"""

import pytest

from policy_engine.data import (
    DOMINANT_PERSON,
    DOMINANT_UNIT,
    JOIN_MONTH,
    JOINER_UNIT,
    MID_YEAR_JOINER,
    ONE_PERSON_PROJECT,
    PEOPLE_PER_NORMAL_UNIT,
    SOLO_PERSON,
    TWO_PERSON_UNIT,
    HoursRow,
    Table,
    generate,
)
from policy_engine.measure import Request, measure
from policy_engine.types import Cell, Dataset, Result

TABLE = generate(0)
SOLO_PERSON_UNIT = next(p.unit for p in TABLE.people if p.person_id == SOLO_PERSON)
PEOPLE = Dataset.of("hours", {"person": "person_id"})


def cell(result: Result, **key: str) -> Cell:
    wanted = tuple(sorted(key.items()))
    (found,) = [c for c in result.cells if c.key == wanted]
    return found


def test_hours_per_unit_are_summed_from_the_rows() -> None:
    result = measure(TABLE, PEOPLE, Request(("unit",), "hours", "sum"))
    assert result.columns == ("unit", "hours")
    for c in result.cells:
        unit = dict(c.key)["unit"]
        rows = [r for r in TABLE.rows if r.unit == unit]
        assert c.value == sum(r.hours for r in rows)
        assert c.n("person") == len({r.person_id for r in rows})
        assert sum(part for _, _, part in c.contributions) == c.value


def test_two_person_unit_has_n_two() -> None:
    result = measure(TABLE, PEOPLE, Request(("unit",), "hours", "sum"))
    assert cell(result, unit=TWO_PERSON_UNIT).n("person") == 2
    assert all(c.n("person") >= 2 for c in result.cells)


def test_profit_per_project_attributes_cost_not_revenue() -> None:
    result = measure(TABLE, PEOPLE, Request(("project_id",), "profit", "sum"))
    revenue = {p.project_id: p.revenue for p in TABLE.projects}
    rate = {p.person_id: p.rate for p in TABLE.people}
    solo = cell(result, project_id=ONE_PERSON_PROJECT)
    cost = sum(
        r.hours * rate[r.person_id]
        for r in TABLE.rows
        if r.project_id == ONE_PERSON_PROJECT
    )
    assert solo.value == revenue[ONE_PERSON_PROJECT] - cost
    assert solo.n("person") == 1
    assert solo.largest_share("person") == 1.0
    others = [c for c in result.cells if c is not solo]
    assert others and all(c.n("person") >= 2 for c in others)


def test_dominant_person_has_seventy_percent_of_sum_and_mean() -> None:
    for stat in ("sum", "mean"):
        result = measure(TABLE, PEOPLE, Request(("unit",), "hours", stat))
        lead = cell(result, unit=DOMINANT_UNIT)
        assert lead.n("person") == PEOPLE_PER_NORMAL_UNIT
        assert lead.largest_share("person") == pytest.approx(0.70)
        assert (
            "person",
            DOMINANT_PERSON,
            max(p for _, _, p in lead.contributions),
        ) in lead.contributions
    rows = [r for r in TABLE.rows if r.unit == DOMINANT_UNIT]
    mean = cell(
        measure(TABLE, PEOPLE, Request(("unit",), "hours", "mean")), unit=DOMINANT_UNIT
    )
    people = len({r.person_id for r in rows})
    assert mean.value == pytest.approx(sum(r.hours for r in rows) / people)
    assert people < len(rows)


def test_jan_jun_and_jan_jul_totals_differ_by_the_joiner() -> None:
    before = Request(("unit",), "hours", "sum", months=tuple(range(1, JOIN_MONTH)))
    through = Request(("unit",), "hours", "sum", months=tuple(range(1, JOIN_MONTH + 1)))
    first = cell(measure(TABLE, PEOPLE, before), unit=JOINER_UNIT)
    second = cell(measure(TABLE, PEOPLE, through), unit=JOINER_UNIT)
    assert first.n("person") >= 12
    assert second.n("person") == first.n("person") + 1
    joiner_july = sum(
        r.hours
        for r in TABLE.rows
        if r.person_id == MID_YEAR_JOINER and r.month == JOIN_MONTH
    )
    assert second.value - first.value == joiner_july > 0


def test_count_of_people_equals_n() -> None:
    result = measure(TABLE, PEOPLE, Request(("unit",), "people", "count"))
    for c in result.cells:
        assert c.value == c.n("person")
        assert c.largest_share("person") == pytest.approx(1 / c.value)


def test_count_of_rows_keeps_people_as_contributors() -> None:
    result = measure(TABLE, PEOPLE, Request(("unit",), "rows", "count"))
    lead = cell(result, unit=DOMINANT_UNIT)
    assert lead.value == len([r for r in TABLE.rows if r.unit == DOMINANT_UNIT])
    assert lead.n("person") == PEOPLE_PER_NORMAL_UNIT
    # Everyone logs one row a month, so the dominant person's row share is
    # an equal share; dominance shows in hours, not in line counts.
    assert lead.largest_share("person") == pytest.approx(1 / PEOPLE_PER_NORMAL_UNIT)


def test_cost_is_hours_times_rate() -> None:
    result = measure(TABLE, PEOPLE, Request(("unit", "month"), "cost", "sum"))
    rate = {p.person_id: p.rate for p in TABLE.people}
    c = cell(result, unit=TWO_PERSON_UNIT, month="01")
    rows = [r for r in TABLE.rows if r.unit == TWO_PERSON_UNIT and r.month == 1]
    assert c.value == sum(r.hours * rate[r.person_id] for r in rows)
    assert result.columns == ("unit", "month", "cost")


def test_grouping_by_the_id_column_releases_it() -> None:
    result = measure(TABLE, PEOPLE, Request(("person_id",), "hours", "sum"))
    assert "person_id" in result.columns
    assert all(c.n("person") == 1 for c in result.cells)


@pytest.mark.parametrize(
    ("request_", "dataset"),
    [
        (Request(("unit",), "salary", "sum"), PEOPLE),
        (Request(("unit",), "people", "mean"), PEOPLE),
        (Request(("unit",), "profit", "sum"), PEOPLE),
        (Request(("team",), "hours", "sum"), PEOPLE),
        (
            Request(("unit",), "hours", "sum"),
            Dataset.of("x", {"customer": "customer_id"}),
        ),
    ],
)
def test_bad_requests_and_declarations_are_refused(
    request_: Request, dataset: Dataset
) -> None:
    with pytest.raises(ValueError):
        measure(TABLE, dataset, request_)


def test_profit_with_a_month_filter_is_refused() -> None:
    """Revenue is for the whole year; months of cost against it is not profit."""
    with pytest.raises(ValueError, match="profit"):
        measure(TABLE, PEOPLE, Request(("project_id",), "profit", "sum", months=(1,)))


@pytest.mark.parametrize("months", [(), (0,), (13,), ("1",), (True,), [1, 2]])
def test_bad_month_filters_are_refused(months: object) -> None:
    """An empty or impossible filter must not become an empty, SAFE result."""
    with pytest.raises(ValueError, match="months"):
        measure(TABLE, PEOPLE, Request(("unit",), "hours", "sum", months=months))  # type: ignore[arg-type]


def test_grouping_by_a_value_column_is_refused() -> None:
    """Group keys name units, projects, months or people, never values."""
    with pytest.raises(ValueError, match="group_by"):
        measure(TABLE, PEOPLE, Request(("hours",), "hours", "sum"))


@pytest.mark.parametrize("measure_", ["hours", "cost"])
def test_a_row_for_an_unknown_person_is_refused_without_the_id(measure_: str) -> None:
    ghost = "p-ghost-99"
    rows = (*TABLE.rows, HoursRow(ghost, "U-alpha", "P-01", 1, 3.0))
    with pytest.raises(ValueError) as caught:
        measure(
            Table(TABLE.people, TABLE.projects, rows),
            PEOPLE,
            Request(("unit",), measure_, "sum"),
        )
    assert ghost not in str(caught.value)


def test_a_row_for_an_unknown_project_is_refused_without_the_id() -> None:
    ghost = "P-ghost"
    rows = (*TABLE.rows, HoursRow("p-alpha-01", "U-alpha", ghost, 1, 3.0))
    with pytest.raises(ValueError) as caught:
        measure(
            Table(TABLE.people, TABLE.projects, rows),
            PEOPLE,
            Request(("unit",), "hours", "sum"),
        )
    assert ghost not in str(caught.value)


def test_a_month_filter_takes_exactly_the_chosen_months() -> None:
    """Not every month up to the last one chosen."""
    result = measure(
        TABLE, PEOPLE, Request(("unit", "month"), "hours", "sum", months=(1, 3))
    )
    assert {dict(c.key)["month"] for c in result.cells} == {"01", "03"}


def test_cells_come_in_group_by_order_without_duplicates() -> None:
    """Rows are ordered by the group-by columns, in the order the request names."""
    group_by = ("project_id", "month")
    result = measure(TABLE, PEOPLE, Request(group_by, "cost", "sum"))
    keys = [tuple(dict(c.key)[column] for column in group_by) for c in result.cells]
    assert keys == sorted(keys)
    assert len(keys) == len(set(keys))


def test_cost_mean_is_the_cost_sum_over_the_people() -> None:
    """A mean is per person (SPEC.md): someone on two projects counts once."""
    unit = SOLO_PERSON_UNIT
    total = cell(measure(TABLE, PEOPLE, Request(("unit",), "cost", "sum")), unit=unit)
    mean = cell(measure(TABLE, PEOPLE, Request(("unit",), "cost", "mean")), unit=unit)
    rows = [r for r in TABLE.rows if r.unit == unit]
    people = {r.person_id for r in rows}
    assert len(rows) > len(people)  # the solo person logs two rows a month
    assert mean.value == pytest.approx(total.value / len(people))
    assert mean.value == pytest.approx(total.value / mean.n("person"))
    assert mean.value != total.value
