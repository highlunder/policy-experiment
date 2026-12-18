"""check(): the rules of SPEC.md, in order. A pure function."""

from policy_engine.policy import rebuilt_dataset, validated_policy
from policy_engine.types import Cell, Dataset, Decision, Policy, Reason, Result, Verdict

FORBIDDEN_COLUMN = "forbidden_column"
FAIL_CLOSED = "fail_closed"
MIN_GROUP_SIZE = "min_group_size"
DOMINANCE = "dominance"

_RULE_ORDER = {FORBIDDEN_COLUMN: 1, FAIL_CLOSED: 2, MIN_GROUP_SIZE: 3, DOMINANCE: 4}


def check(result: Result, policy: Policy, dataset: Dataset) -> Decision:
    problems: list[str] = []
    checked_policy = validated_policy(policy)
    if isinstance(checked_policy, tuple):
        problems.extend(checked_policy)
    declaration = rebuilt_dataset(dataset)
    if isinstance(declaration, str):
        problems.append(declaration)
    rebuilt = _rebuilt_result(result)
    if isinstance(rebuilt, str):
        problems.append(rebuilt)
    if (
        isinstance(checked_policy, tuple)
        or isinstance(declaration, str)
        or isinstance(rebuilt, str)
    ):
        return Decision(
            Verdict.VIOLATION,
            tuple(
                Reason(FAIL_CLOSED, None, Verdict.VIOLATION, problem)
                for problem in problems
            ),
        )

    reasons = [
        Reason(FORBIDDEN_COLUMN, None, Verdict.VIOLATION, f"column {column!r}")
        for column in sorted(
            set(rebuilt.columns) & set(checked_policy.forbidden_columns)
        )
    ]
    declared = declaration.entity_types()
    for row, cell in enumerate(rebuilt.cells):
        checked = _validated(cell, declared)
        if isinstance(checked, str):
            reasons.append(Reason(FAIL_CLOSED, row, Verdict.VIOLATION, checked))
        else:
            reasons.extend(_threshold_reasons(row, checked, checked_policy, declared))
    reasons.sort(key=lambda r: (_RULE_ORDER[r.rule], -1 if r.row is None else r.row))
    verdict = max((reason.verdict for reason in reasons), default=Verdict.SAFE)
    return Decision(verdict, tuple(reasons))


def _rebuilt_result(result: object) -> Result | str:
    """Rebuild the result, so its invariants hold even if it was changed."""
    if not isinstance(result, Result):
        return f"not a Result: {type(result).__name__}"
    try:
        return Result(columns=result.columns, cells=result.cells)
    except (TypeError, ValueError) as error:
        return f"invalid result: {error}"


def _validated(cell: object, declared: frozenset[str]) -> Cell | str:
    """Rebuild the cell, so its invariants hold even if it was built by hand.

    Returns the rebuilt cell, or the problem that makes it fail closed.
    """
    if not isinstance(cell, Cell):
        return f"not a Cell: {type(cell).__name__}"
    try:
        rebuilt = Cell(
            key=cell.key,
            value=cell.value,
            stat=cell.stat,
            contributions=cell.contributions,
        )
    except (TypeError, ValueError) as error:
        return f"invalid cell: {error}"
    if not rebuilt.contributions:
        return "no contributions"
    missing = sorted(declared - rebuilt.entities())
    if missing:
        return f"no contributions for declared entity {', '.join(missing)}"
    return rebuilt


def _threshold_reasons(
    row: int, cell: Cell, policy: Policy, declared: frozenset[str]
) -> list[Reason]:
    """Rules 3 and 4: one reason per rule, naming every entity type that fired."""
    entities = sorted(declared | cell.entities())
    reasons: list[Reason] = []
    small = [
        f"{entity} n={cell.n(entity)}"
        for entity in entities
        if cell.n(entity) < policy.min_group_size
    ]
    if small:
        reasons.append(
            Reason(
                MIN_GROUP_SIZE,
                row,
                policy.on_small_group,
                f"{', '.join(small)} < k={policy.min_group_size}",
            )
        )
    dominant = [
        f"{entity} share={cell.largest_share(entity):.2f}"
        for entity in entities
        if cell.largest_share(entity) > policy.max_share
    ]
    if dominant:
        reasons.append(
            Reason(
                DOMINANCE,
                row,
                Verdict.HOLD,
                f"{', '.join(dominant)} > max_share={policy.max_share}",
            )
        )
    return reasons
