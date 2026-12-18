import dataclasses
import math
from collections.abc import Iterator

import pytest

from policy_engine import Cell, Dataset, Policy, Result, Verdict, check
from policy_engine.engine import (
    DOMINANCE,
    FAIL_CLOSED,
    FORBIDDEN_COLUMN,
    MIN_GROUP_SIZE,
)

K = 3
MAX_SHARE = 0.5


@pytest.fixture
def policy() -> Policy:
    return Policy(
        forbidden_columns=frozenset({"person_id"}),
        min_group_size=K,
        max_share=MAX_SHARE,
        on_small_group=Verdict.HOLD,
    )


@pytest.fixture
def dataset() -> Dataset:
    return Dataset.of("hours", {"person": "person_id"})


def people(*hours: float, prefix: str = "p") -> dict[str, dict[str, float]]:
    return {"person": {f"{prefix}{i}": h for i, h in enumerate(hours)}}


def cell(unit: str, contributions: dict[str, dict[str, float]]) -> Cell:
    total = sum(sum(parts.values()) for parts in contributions.values())
    return Cell.of({"unit": unit}, total, "sum", contributions)


def result(*cells: Cell, columns: tuple[str, ...] = ("unit", "hours")) -> Result:
    return Result(columns=columns, cells=cells)


EVEN = people(10, 10, 10, 10)


def test_safe_when_no_rule_fires(policy: Policy, dataset: Dataset) -> None:
    decision = check(result(cell("A", EVEN), cell("B", EVEN)), policy, dataset)
    assert decision.verdict is Verdict.SAFE
    assert decision.reasons == ()


def test_forbidden_column_is_a_violation_of_the_whole_result(
    policy: Policy, dataset: Dataset
) -> None:
    decision = check(
        result(cell("A", EVEN), columns=("unit", "person_id", "hours")),
        policy,
        dataset,
    )
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (FORBIDDEN_COLUMN, None)
    assert "person_id" in reason.detail


@pytest.mark.parametrize(
    ("group", "expected"),
    [(K, Verdict.SAFE), (K - 1, Verdict.HOLD)],
)
def test_min_group_size_boundary(
    policy: Policy, dataset: Dataset, group: int, expected: Verdict
) -> None:
    decision = check(result(cell("A", people(*[10] * group))), policy, dataset)
    assert decision.verdict is expected


def test_small_group_takes_the_policy_verdict(policy: Policy, dataset: Dataset) -> None:
    strict = dataclasses.replace(policy, on_small_group=Verdict.VIOLATION)
    decision = check(result(cell("C", people(10, 10))), strict, dataset)
    assert decision.verdict is Verdict.VIOLATION
    assert [r.rule for r in decision.reasons] == [MIN_GROUP_SIZE]


def test_zero_parts_do_not_count_towards_n(policy: Policy, dataset: Dataset) -> None:
    decision = check(result(cell("A", people(10, 10, 0, 0))), policy, dataset)
    assert decision.verdict is Verdict.HOLD
    assert "person n=2" in decision.reasons[0].detail


@pytest.mark.parametrize(
    ("hours", "expected"),
    [
        ((50, 25, 25), Verdict.SAFE),
        ((51, 25, 24), Verdict.HOLD),
    ],
)
def test_dominance_boundary(
    policy: Policy, dataset: Dataset, hours: tuple[float, ...], expected: Verdict
) -> None:
    decision = check(result(cell("A", people(*hours))), policy, dataset)
    assert decision.verdict is expected


def test_the_spec_example_is_held(policy: Policy, dataset: Dataset) -> None:
    decision = check(result(cell("A", people(700, 100, 80, 70, 50))), policy, dataset)
    assert decision.verdict is Verdict.HOLD
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (DOMINANCE, 0)
    assert "person share=0.70" in reason.detail


def test_the_strictest_entity_type_decides(policy: Policy) -> None:
    two_types = Dataset.of("hours", {"person": "person_id", "customer": "customer_id"})
    contributions = {**people(*[1] * 12), "customer": {"c0": 12.0}}
    decision = check(result(cell("A", contributions)), policy, two_types)
    rules = {r.rule: r.detail for r in decision.reasons}
    assert decision.verdict is Verdict.HOLD
    assert "customer n=1" in rules[MIN_GROUP_SIZE]
    assert "person" not in rules[MIN_GROUP_SIZE]
    assert "customer share=1.00" in rules[DOMINANCE]


def test_an_undeclared_entity_type_still_counts(
    policy: Policy, dataset: Dataset
) -> None:
    contributions = {**EVEN, "customer": {"c0": 40.0}}
    decision = check(result(cell("A", contributions)), policy, dataset)
    assert decision.verdict is Verdict.HOLD
    assert any("customer n=1" in r.detail for r in decision.reasons)


def test_a_missing_declared_entity_fails_closed(policy: Policy) -> None:
    two_types = Dataset.of("hours", {"person": "person_id", "customer": "customer_id"})
    decision = check(result(cell("A", EVEN)), policy, two_types)
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (FAIL_CLOSED, 0)
    assert "customer" in reason.detail


def test_a_cell_without_contributions_fails_closed(
    policy: Policy, dataset: Dataset
) -> None:
    empty = Cell.of({"unit": "A"}, 0.0, "count", {})
    decision = check(result(empty), policy, dataset)
    assert decision.verdict is Verdict.VIOLATION
    assert decision.reasons[0].detail == "no contributions"


def tampered(valid: Cell, **fields: object) -> Cell:
    """A cell changed after construction, as code in the same process could."""
    for name, value in fields.items():
        object.__setattr__(valid, name, value)
    return valid


@pytest.mark.parametrize(
    "fields",
    [
        {"contributions": (("person", "a", math.nan), ("person", "b", 1.0))},
        {"value": math.inf},
        {"stat": "max"},
        {"contributions": (("person", "a", 1.0), ("person", "a", 1.0))},
    ],
    ids=["nan-part", "inf-value", "max-stat", "duplicate-contributor"],
)
def test_a_tampered_cell_fails_closed(
    policy: Policy, dataset: Dataset, fields: dict[str, object]
) -> None:
    decision = check(result(tampered(cell("A", EVEN), **fields)), policy, dataset)
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (FAIL_CLOSED, 0)


def test_something_that_is_not_a_cell_fails_closed(
    policy: Policy, dataset: Dataset
) -> None:
    not_a_cell = {"key": {"unit": "A"}, "value": 40.0, "n": 50}
    decision = check(
        Result(columns=("unit", "hours"), cells=(not_a_cell,)),  # type: ignore[arg-type]
        policy,
        dataset,
    )
    assert decision.verdict is Verdict.VIOLATION
    assert "not a Cell" in decision.reasons[0].detail


@pytest.mark.parametrize(
    "change",
    [
        {"min_group_size": 0},
        {"min_group_size": 2.5},
        {"min_group_size": True},
        {"max_share": 0.0},
        {"max_share": 1.5},
        {"max_share": math.nan},
        {"on_small_group": Verdict.SAFE},
        {"forbidden_columns": "person_id"},
        {"forbidden_columns": frozenset({"person_id", 1})},
    ],
    ids=str,
)
def test_an_invalid_policy_fails_closed(
    policy: Policy, dataset: Dataset, change: dict[str, object]
) -> None:
    invalid = dataclasses.replace(policy, **change)  # type: ignore[arg-type]
    decision = check(result(cell("A", EVEN)), invalid, dataset)
    assert decision.verdict is Verdict.VIOLATION
    assert all(r.rule == FAIL_CLOSED and r.row is None for r in decision.reasons)


def test_max_share_of_one_is_valid(policy: Policy, dataset: Dataset) -> None:
    lenient = dataclasses.replace(policy, max_share=1.0)
    decision = check(result(cell("A", people(100, 1, 1))), lenient, dataset)
    assert decision.verdict is Verdict.SAFE


def test_an_empty_dataset_declaration_fails_closed(policy: Policy) -> None:
    empty = object.__new__(Dataset)
    object.__setattr__(empty, "name", "hours")
    object.__setattr__(empty, "protected_entities", ())
    decision = check(result(cell("A", EVEN)), policy, empty)
    assert decision.verdict is Verdict.VIOLATION
    assert "at least one protected entity" in decision.reasons[0].detail


def test_rules_combine_in_order_with_the_worst_verdict(
    policy: Policy, dataset: Dataset
) -> None:
    decision = check(
        result(
            cell("A", EVEN),
            cell("B", people(70, 10, 10, 10)),
            cell("C", people(10, 10)),
            Cell.of({"unit": "D"}, 0.0, "count", {}),
            columns=("unit", "person_id", "hours"),
        ),
        policy,
        dataset,
    )
    assert decision.verdict is Verdict.VIOLATION
    assert [(r.rule, r.row, r.verdict) for r in decision.reasons] == [
        (FORBIDDEN_COLUMN, None, Verdict.VIOLATION),
        (FAIL_CLOSED, 3, Verdict.VIOLATION),
        (MIN_GROUP_SIZE, 2, Verdict.HOLD),
        (DOMINANCE, 1, Verdict.HOLD),
    ]


def test_hold_and_safe_rows_give_hold(policy: Policy, dataset: Dataset) -> None:
    decision = check(
        result(cell("A", EVEN), cell("B", people(70, 10, 10, 10))), policy, dataset
    )
    assert decision.verdict is Verdict.HOLD
    assert [r.row for r in decision.reasons] == [1]


def test_one_reason_per_rule_per_cell(policy: Policy) -> None:
    two_types = Dataset.of("hours", {"person": "person_id", "customer": "customer_id"})
    contributions = {**people(10, 10), "customer": {"c0": 20.0}}
    decision = check(result(cell("A", contributions)), policy, two_types)
    assert [r.rule for r in decision.reasons] == [MIN_GROUP_SIZE, DOMINANCE]
    assert "customer n=1" in decision.reasons[0].detail
    assert "person n=2" in decision.reasons[0].detail


def test_the_analyst_sees_the_verdict_only(policy: Policy, dataset: Dataset) -> None:
    decision = check(result(cell("A", people(700, 100, 80, 70, 50))), policy, dataset)
    view = decision.for_analyst()
    assert view.verdict is Verdict.HOLD
    assert not hasattr(view, "reasons")


def test_check_is_deterministic(policy: Policy, dataset: Dataset) -> None:
    released = result(cell("A", EVEN), cell("B", people(70, 10, 10, 10)))
    assert check(released, policy, dataset) == check(released, policy, dataset)


def test_a_string_for_columns_is_refused_not_split_into_letters(
    policy: Policy, dataset: Dataset
) -> None:
    with pytest.raises(TypeError, match="columns must be"):
        Result(columns="person_id", cells=(cell("A", EVEN),))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "columns",
    ["person_id", ("unit", 7), ("unit", "unit")],
    ids=["string", "non-string", "duplicate"],
)
def test_a_tampered_result_fails_closed(
    policy: Policy, dataset: Dataset, columns: object
) -> None:
    released = result(cell("A", EVEN))
    object.__setattr__(released, "columns", columns)
    decision = check(released, policy, dataset)
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (FAIL_CLOSED, None)


def test_result_normalises_lists_to_tuples() -> None:
    released = Result(columns=["unit", "hours"], cells=[cell("A", EVEN)])  # type: ignore[arg-type]
    assert released.columns == ("unit", "hours")
    assert isinstance(released.cells, tuple)
    assert hash(released) == hash(result(cell("A", EVEN)))


def test_a_tampered_dataset_fails_closed(policy: Policy, dataset: Dataset) -> None:
    object.__setattr__(
        dataset, "protected_entities", (("person", "person_id"), ("person", "x"))
    )
    decision = check(result(cell("A", EVEN)), policy, dataset)
    assert decision.verdict is Verdict.VIOLATION
    assert "duplicate" in decision.reasons[0].detail


def two_entities() -> Dataset:
    return Dataset.of("hours", {"person": "person_id", "customer": "customer_id"})


def test_a_dataset_that_hides_its_entities_fails_closed(policy: Policy) -> None:
    """The rules must use the rebuilt declaration, not the caller's object."""

    class Lying(Dataset):
        def entity_types(self) -> frozenset[str]:
            return frozenset()

    lying = Lying.of("hours", dict(two_entities().protected_entities))
    decision = check(result(cell("A", EVEN)), policy, lying)
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (FAIL_CLOSED, 0)
    assert "customer" in reason.detail


def test_a_dataset_that_can_be_read_only_once_fails_closed(policy: Policy) -> None:
    once = two_entities()
    object.__setattr__(once, "protected_entities", iter(once.protected_entities))
    decision = check(result(cell("A", EVEN)), policy, once)
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert (reason.rule, reason.row) == (FAIL_CLOSED, 0)
    assert "customer" in reason.detail


def test_a_policy_that_changes_after_validation_is_not_used(dataset: Dataset) -> None:
    """Each field is read once, so what was validated is what the rules use."""
    reads: list[str] = []

    class Shifting(Policy):
        def __getattribute__(self, name: str) -> object:
            if name == "min_group_size":
                reads.append(name)
                return K if len(reads) == 1 else 0
            return super().__getattribute__(name)

    shifting = Shifting(frozenset(), K, 1.0, Verdict.HOLD)
    decision = check(result(cell("A", people(10, 10))), shifting, dataset)
    assert decision.verdict is Verdict.HOLD
    assert len(reads) == 1


class NeverSmall(int):
    def __gt__(self, other: object) -> bool:
        return False


class NeverExceeded(float):
    def __lt__(self, other: object) -> bool:
        return False


class ReadOnce(list[str]):
    def __iter__(self) -> Iterator[str]:
        items = list(super().__iter__())
        self.clear()
        return iter(items)


class Unmatched(str):
    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        return False

    def __hash__(self) -> int:
        return 0


class TurnsIntoNan(float):
    def __float__(self) -> float:
        return math.nan


def test_a_group_size_that_lies_in_comparisons_is_not_used(dataset: Dataset) -> None:
    policy = Policy(frozenset(), NeverSmall(K), 1.0, Verdict.HOLD)
    decision = check(result(cell("A", people(10, 10))), policy, dataset)
    assert [reason.rule for reason in decision.reasons] == [MIN_GROUP_SIZE]


def test_a_max_share_that_lies_in_comparisons_is_not_used(dataset: Dataset) -> None:
    policy = Policy(frozenset(), 1, NeverExceeded(MAX_SHARE), Verdict.HOLD)
    decision = check(result(cell("A", people(70, 10, 10, 10))), policy, dataset)
    assert [reason.rule for reason in decision.reasons] == [DOMINANCE]


@pytest.mark.parametrize(
    ("forbidden", "column"),
    [
        (ReadOnce(["person_id"]), "person_id"),
        (frozenset({Unmatched("person_id")}), "person_id"),
        (frozenset({"person_id"}), Unmatched("person_id")),
    ],
    ids=["list-read-once", "policy-name", "released-name"],
)
def test_a_disguised_forbidden_column_is_still_found(
    dataset: Dataset, forbidden: frozenset[str], column: str
) -> None:
    policy = Policy(forbidden, K, MAX_SHARE, Verdict.HOLD)
    released = result(cell("A", EVEN), columns=("unit", column, "hours"))
    decision = check(released, policy, dataset)
    assert decision.verdict is Verdict.VIOLATION
    assert [reason.rule for reason in decision.reasons] == [FORBIDDEN_COLUMN]


class ClaimsToBeSum(str):
    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        return other == "sum"

    def __hash__(self) -> int:
        return hash("sum")


def test_a_disguised_statistic_is_refused() -> None:
    with pytest.raises(ValueError, match="stat must be one of"):
        Cell.of({"unit": "A"}, 40.0, ClaimsToBeSum("max"), EVEN)  # type: ignore[arg-type]


def test_a_part_that_turns_into_nan_is_refused() -> None:
    with pytest.raises(ValueError, match="finite"):
        cell("A", people(TurnsIntoNan(70), 10, 10, 10))


@pytest.mark.parametrize(
    "contributions",
    [
        (("person", 4711, 10.0),),
        (("person", "id-4711", math.nan),),
        (("person", "id-4711", "10"),),
    ],
    ids=["non-string-id", "nan-part", "string-part"],
)
def test_a_reason_never_carries_an_id_or_a_value(
    policy: Policy, dataset: Dataset, contributions: tuple[object, ...]
) -> None:
    decision = check(
        result(tampered(cell("A", EVEN), contributions=contributions)),
        policy,
        dataset,
    )
    assert decision.verdict is Verdict.VIOLATION
    [reason] = decision.reasons
    assert "4711" not in reason.detail
    assert "nan" not in reason.detail
    assert "'10'" not in reason.detail


@pytest.mark.parametrize("not_a_verdict", [True, 1, 2], ids=["True", "1", "2"])
def test_on_small_group_must_be_a_verdict_not_an_equal_int(
    policy: Policy, dataset: Dataset, not_a_verdict: object
) -> None:
    invalid = dataclasses.replace(policy, on_small_group=not_a_verdict)  # type: ignore[arg-type]
    decision = check(result(cell("A", EVEN)), invalid, dataset)
    assert decision.verdict is Verdict.VIOLATION
    assert all(type(r.verdict) is Verdict for r in decision.reasons)
