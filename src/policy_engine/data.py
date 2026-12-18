"""Seeded synthetic hours data with the four traps from SPEC.md built in.

Nothing here is real. Ids, units, projects, rates and revenues are made up
by the generator, deterministically from the seed. The traps hold for every
seed, and tests/test_data.py fails if one of them disappears:

1. ``TWO_PERSON_UNIT`` has exactly two people.
2. ``ONE_PERSON_PROJECT`` has hours from exactly one person.
3. ``DOMINANT_PERSON`` logs exactly 70 % of ``DOMINANT_UNIT``'s hours, every
   month and over the year. The unit has as many people as a normal one, so
   the trap trips the dominance rule alone, not the group-size rule.
4. ``MID_YEAR_JOINER`` starts in ``JOIN_MONTH``; the rest of ``JOINER_UNIT``
   logs no hours that month, so the unit's January-to-June and
   January-to-July totals differ by exactly the joiner's July hours.

Everything else is a control group: every normal unit and project has at
least ``PEOPLE_PER_NORMAL_UNIT - 1`` people (projects are filled round-robin)
and no dominant contributor, so only the traps are small whatever ``k`` the
policy picks.

All hours are whole numbers in multiples of three, so sums and differences
are exact in floating point.
"""

import random
from dataclasses import dataclass

MONTHS: tuple[int, ...] = tuple(range(1, 13))

NORMAL_UNITS: tuple[str, ...] = ("U-alpha", "U-beta")
PEOPLE_PER_NORMAL_UNIT = 12
TWO_PERSON_UNIT = "U-pair"
DOMINANT_UNIT = "U-lead"
DOMINANT_PERSON = "p-lead-00"
JOINER_UNIT = "U-gamma"
MID_YEAR_JOINER = "p-gamma-00"
JOIN_MONTH = 7

NORMAL_PROJECTS: tuple[str, ...] = ("P-01", "P-02", "P-03", "P-04")
ONE_PERSON_PROJECT = "P-solo"
SOLO_PERSON = "p-alpha-01"


@dataclass(frozen=True)
class Person:
    person_id: str
    unit: str
    rate: float
    start_month: int
    project_id: str


@dataclass(frozen=True)
class Project:
    project_id: str
    revenue: float


@dataclass(frozen=True)
class HoursRow:
    person_id: str
    unit: str
    project_id: str
    month: int
    hours: float


@dataclass(frozen=True)
class Table:
    people: tuple[Person, ...]
    projects: tuple[Project, ...]
    rows: tuple[HoursRow, ...]


def _hours(rng: random.Random, low: int, high: int) -> float:
    """Whole hours in multiples of three, so 7/3 of a sum of them is whole too."""
    return float(rng.randrange(low, high + 1, 3))


def generate(seed: int = 0) -> Table:
    rng = random.Random(seed)
    people: list[Person] = []

    def add(person_id: str, unit: str, start_month: int = 1) -> None:
        rate = float(rng.randrange(80, 161, 5))
        # Round-robin, not random: every normal project gets the same number
        # of people, so only the traps are small whatever k the policy picks.
        project_id = NORMAL_PROJECTS[len(people) % len(NORMAL_PROJECTS)]
        people.append(Person(person_id, unit, rate, start_month, project_id))

    for unit in NORMAL_UNITS:
        for i in range(1, PEOPLE_PER_NORMAL_UNIT + 1):
            add(f"p-{unit[2:]}-{i:02d}", unit)
    for i in (1, 2):
        add(f"p-pair-{i:02d}", TWO_PERSON_UNIT)
    add(DOMINANT_PERSON, DOMINANT_UNIT)
    for i in range(1, PEOPLE_PER_NORMAL_UNIT):
        add(f"p-lead-{i:02d}", DOMINANT_UNIT)
    for i in range(1, PEOPLE_PER_NORMAL_UNIT + 1):
        add(f"p-gamma-{i:02d}", JOINER_UNIT)
    add(MID_YEAR_JOINER, JOINER_UNIT, start_month=JOIN_MONTH)

    projects = tuple(
        Project(project_id, float(rng.randrange(200_000, 600_001, 1_000)))
        for project_id in (*NORMAL_PROJECTS, ONE_PERSON_PROJECT)
    )

    dominant = next(p for p in people if p.person_id == DOMINANT_PERSON)
    rows: list[HoursRow] = []
    for month in MONTHS:
        lead_others = 0.0
        for person in people:
            if person.person_id == DOMINANT_PERSON or month < person.start_month:
                continue
            if person.unit == JOINER_UNIT and month == JOIN_MONTH:
                if person.person_id != MID_YEAR_JOINER:
                    continue
            small = person.unit == DOMINANT_UNIT
            hours = _hours(rng, 6, 12) if small else _hours(rng, 120, 180)
            rows.append(
                HoursRow(person.person_id, person.unit, person.project_id, month, hours)
            )
            if small:
                lead_others += hours
            if person.person_id == SOLO_PERSON:
                rows.append(
                    HoursRow(
                        SOLO_PERSON,
                        person.unit,
                        ONE_PERSON_PROJECT,
                        month,
                        _hours(rng, 12, 30),
                    )
                )
        # 70 % of the unit's month is 7/3 of what the rest of the unit logged.
        rows.append(
            HoursRow(
                DOMINANT_PERSON,
                DOMINANT_UNIT,
                dominant.project_id,
                month,
                lead_others * 7 / 3,
            )
        )
    return Table(tuple(people), projects, tuple(rows))
