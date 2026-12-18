import dataclasses
import math

import pytest

from policy_engine import Cell, Dataset, Decision, Reason, Verdict

UNIT_HOURS = {"person": {"a": 700.0, "b": 100.0, "c": 80.0, "d": 70.0, "e": 50.0}}


def test_cell_of_normalises_mapping_order() -> None:
    first = Cell.of(
        {"unit": "A", "month": "01"}, 3.0, "sum", {"person": {"x": 1.0, "y": 2.0}}
    )
    second = Cell.of(
        {"month": "01", "unit": "A"}, 3.0, "sum", {"person": {"y": 2.0, "x": 1.0}}
    )
    assert first == second
    assert hash(first) == hash(second)


def test_cell_is_immutable() -> None:
    cell = Cell.of({"unit": "A"}, 1000.0, "sum", UNIT_HOURS)
    with pytest.raises(dataclasses.FrozenInstanceError):
        cell.value = 1.0  # type: ignore[misc]
    with pytest.raises(TypeError):
        cell.contributions[0] = ("person", "a", 1.0)  # type: ignore[index]


def test_cell_n_and_share_for_the_spec_example() -> None:
    cell = Cell.of({"unit": "A"}, 1000.0, "sum", UNIT_HOURS)
    assert cell.n("person") == 5
    assert cell.largest_share("person") == pytest.approx(0.70)


def test_cell_n_ignores_zero_parts() -> None:
    cell = Cell.of({"unit": "A"}, 5.0, "sum", {"person": {"a": 5.0, "idle": 0.0}})
    assert cell.n("person") == 1


def test_cell_share_uses_absolute_values() -> None:
    cell = Cell.of({"project": "P"}, 0.0, "sum", {"person": {"a": -30.0, "b": 10.0}})
    assert cell.largest_share("person") == pytest.approx(0.75)


def test_cell_keeps_entity_types_apart() -> None:
    cell = Cell.of(
        {"unit": "A"},
        12.0,
        "count",
        {"person": {str(i): 1.0 for i in range(12)}, "customer": {"c1": 12.0}},
    )
    assert cell.entities() == {"person", "customer"}
    assert cell.n("person") == 12
    assert cell.n("customer") == 1
    assert cell.largest_share("customer") == pytest.approx(1.0)


def test_cell_with_no_parts_for_an_entity() -> None:
    cell = Cell.of({"unit": "A"}, 0.0, "count", {})
    assert cell.n("person") == 0
    assert cell.largest_share("person") == 0.0


def test_verdict_max_is_the_worst() -> None:
    assert max(Verdict.SAFE, Verdict.VIOLATION, Verdict.HOLD) is Verdict.VIOLATION


def test_dataset_of_normalises_and_lists_entity_types() -> None:
    dataset = Dataset.of("hours", {"person": "person_id", "customer": "customer_id"})
    assert dataset == Dataset.of(
        "hours", {"customer": "customer_id", "person": "person_id"}
    )
    assert dataset.entity_types() == {"person", "customer"}


def test_analyst_view_carries_no_reasons() -> None:
    decision = Decision(
        Verdict.HOLD, (Reason("dominance", 3, Verdict.HOLD, "share 0.70 > 0.50"),)
    )
    view = decision.for_analyst()
    assert view.verdict is Verdict.HOLD
    assert [field.name for field in dataclasses.fields(view)] == ["verdict"]


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_cell_refuses_a_non_finite_part(bad: float) -> None:
    with pytest.raises(ValueError, match="part must be finite"):
        Cell.of({"unit": "A"}, 2.0, "sum", {"person": {"a": bad, "b": 1.0, "c": 1.0}})


@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_cell_refuses_a_non_finite_value(bad: float) -> None:
    with pytest.raises(ValueError, match="value must be finite"):
        Cell.of({"unit": "A"}, bad, "sum", {"person": {"a": 1.0}})


def test_cell_refuses_a_non_numeric_part() -> None:
    with pytest.raises(TypeError, match="part must be a number"):
        Cell(key=(), value=1.0, stat="sum", contributions=(("person", "a", True),))


@pytest.mark.parametrize("stat", ["max", "min", "median", ""])
def test_cell_refuses_an_unsupported_statistic(stat: str) -> None:
    with pytest.raises(ValueError, match="stat must be one of"):
        Cell.of({"unit": "A"}, 1.0, stat, {"person": {"a": 1.0}})  # type: ignore[arg-type]


def test_direct_constructor_normalises_lists_to_sorted_tuples() -> None:
    direct = Cell(
        key=[("unit", "A")],  # type: ignore[arg-type]
        value=3,
        stat="sum",
        contributions=[("person", "y", 2.0), ("person", "x", 1)],  # type: ignore[arg-type]
    )
    assert direct == Cell.of(
        {"unit": "A"}, 3.0, "sum", {"person": {"x": 1.0, "y": 2.0}}
    )
    assert hash(direct) == hash(
        Cell.of({"unit": "A"}, 3.0, "sum", {"person": {"x": 1, "y": 2}})
    )


def test_cell_refuses_a_duplicate_contributor() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        Cell(
            key=(),
            value=2.0,
            stat="sum",
            contributions=(("person", "a", 1.0), ("person", "a", 1.0)),
        )


def test_cell_refuses_a_duplicate_key_column() -> None:
    with pytest.raises(ValueError, match="duplicate name in key"):
        Cell(
            key=(("unit", "A"), ("unit", "B")), value=1.0, stat="sum", contributions=()
        )


def test_dataset_refuses_an_empty_declaration() -> None:
    with pytest.raises(ValueError, match="at least one protected entity"):
        Dataset.of("hours", {})


def test_dataset_refuses_a_duplicate_entity_type() -> None:
    with pytest.raises(ValueError, match="duplicate name"):
        Dataset("hours", (("person", "person_id"), ("person", "employee_no")))
