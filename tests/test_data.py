"""One test per trap in SPEC.md; each fails if the generator stops producing it."""

import math
from collections import defaultdict
from collections.abc import Iterable

import pytest

from policy_engine.data import (
    DOMINANT_PERSON,
    DOMINANT_UNIT,
    JOIN_MONTH,
    JOINER_UNIT,
    MID_YEAR_JOINER,
    MONTHS,
    NORMAL_PROJECTS,
    NORMAL_UNITS,
    ONE_PERSON_PROJECT,
    PEOPLE_PER_NORMAL_UNIT,
    TWO_PERSON_UNIT,
    Table,
    generate,
)

SEEDS = (0, 1, 2026)


def hours_by_person(
    table: Table, unit: str, months: Iterable[int] = MONTHS
) -> dict[str, float]:
    wanted = set(months)
    total: defaultdict[str, float] = defaultdict(float)
    for row in table.rows:
        if row.unit == unit and row.month in wanted:
            total[row.person_id] += row.hours
    return dict(total)


@pytest.mark.parametrize("seed", SEEDS)
def test_generate_is_deterministic(seed: int) -> None:
    assert generate(seed) == generate(seed)


def test_different_seeds_give_different_rows() -> None:
    assert generate(0).rows != generate(1).rows


@pytest.mark.parametrize("seed", SEEDS)
def test_rows_are_consistent(seed: int) -> None:
    table = generate(seed)
    unit_of = {person.person_id: person.unit for person in table.people}
    project_ids = {project.project_id for project in table.projects}
    assert table.rows
    for row in table.rows:
        assert row.month in MONTHS
        assert math.isfinite(row.hours) and row.hours > 0
        assert row.hours == int(row.hours), "whole hours keep differencing exact"
        assert unit_of[row.person_id] == row.unit
        assert row.project_id in project_ids


@pytest.mark.parametrize("seed", SEEDS)
def test_trap_two_person_unit(seed: int) -> None:
    hours = hours_by_person(generate(seed), TWO_PERSON_UNIT)
    assert len(hours) == 2
    assert all(total > 0 for total in hours.values())


@pytest.mark.parametrize("seed", SEEDS)
def test_trap_one_person_project(seed: int) -> None:
    table = generate(seed)
    people = {
        row.person_id
        for row in table.rows
        if row.project_id == ONE_PERSON_PROJECT and row.hours > 0
    }
    assert len(people) == 1
    assert ONE_PERSON_PROJECT in {project.project_id for project in table.projects}


@pytest.mark.parametrize("seed", SEEDS)
def test_trap_dominant_person_has_seventy_percent(seed: int) -> None:
    table = generate(seed)
    year = hours_by_person(table, DOMINANT_UNIT)
    assert len(year) == PEOPLE_PER_NORMAL_UNIT
    assert year[DOMINANT_PERSON] / sum(year.values()) == pytest.approx(0.70)
    for month in MONTHS:
        monthly = hours_by_person(table, DOMINANT_UNIT, [month])
        assert monthly[DOMINANT_PERSON] / sum(monthly.values()) == pytest.approx(0.70)


@pytest.mark.parametrize("seed", SEEDS)
def test_trap_mid_year_joiner_differencing(seed: int) -> None:
    table = generate(seed)
    joiner_months = {
        row.month for row in table.rows if row.person_id == MID_YEAR_JOINER
    }
    assert joiner_months and min(joiner_months) == JOIN_MONTH

    before = hours_by_person(table, JOINER_UNIT, range(1, JOIN_MONTH))
    through = hours_by_person(table, JOINER_UNIT, range(1, JOIN_MONTH + 1))
    assert MID_YEAR_JOINER not in before
    assert len(before) >= 12 and len(through) == len(before) + 1
    joiner_july = through[MID_YEAR_JOINER]
    assert joiner_july > 0
    assert sum(through.values()) - sum(before.values()) == joiner_july


# Controls: only the traps are small. These hold for any k up to
# PEOPLE_PER_NORMAL_UNIT - 1 and any max_share above 2 / group size, so the
# acceptance fixture can pick its values without rebuilding the data.


def project_hours_by_person(table: Table, project_id: str) -> dict[str, float]:
    total: defaultdict[str, float] = defaultdict(float)
    for row in table.rows:
        if row.project_id == project_id:
            total[row.person_id] += row.hours
    return dict(total)


@pytest.mark.parametrize("seed", SEEDS)
def test_control_normal_units_are_large_and_undominated(seed: int) -> None:
    table = generate(seed)
    for unit in (*NORMAL_UNITS, JOINER_UNIT):
        hours = hours_by_person(table, unit)
        assert len(hours) >= PEOPLE_PER_NORMAL_UNIT
        assert max(hours.values()) / sum(hours.values()) < 2 / len(hours)


@pytest.mark.parametrize("seed", SEEDS)
def test_control_normal_projects_are_equal_sized_and_undominated(seed: int) -> None:
    table = generate(seed)
    sizes = {p: len(project_hours_by_person(table, p)) for p in NORMAL_PROJECTS}
    assert max(sizes.values()) - min(sizes.values()) <= 1, sizes
    assert min(sizes.values()) >= PEOPLE_PER_NORMAL_UNIT - 1
    for project_id in NORMAL_PROJECTS:
        hours = project_hours_by_person(table, project_id)
        assert max(hours.values()) / sum(hours.values()) < 2 / len(hours)
