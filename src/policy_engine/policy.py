"""Policy validation: an invalid policy must never let a result through."""

import math

from policy_engine.types import Dataset, Policy, Verdict

SMALL_GROUP_VERDICTS = frozenset({Verdict.HOLD, Verdict.VIOLATION})


def validated_policy(policy: object) -> Policy | tuple[str, ...]:
    """Copy the policy into plain builtins; returns the copy, or its problems.

    Each field is read once and the copy is what gets validated, so neither a
    policy that changes nor a field that lies in comparisons reaches the rules.
    """
    if not isinstance(policy, Policy):
        return (f"not a Policy: {type(policy).__name__}",)
    raw_k = policy.min_group_size
    raw_share = policy.max_share
    raw_columns = policy.forbidden_columns
    small_group = policy.on_small_group
    problems: list[str] = []

    k = 0
    if isinstance(raw_k, int) and not isinstance(raw_k, bool):
        k = int(raw_k)
    if k < 1:
        problems.append(f"min_group_size must be an integer >= 1, got {raw_k!r}")

    share = math.nan
    if isinstance(raw_share, int | float) and not isinstance(raw_share, bool):
        share = float(raw_share)
    if not 0 < share <= 1:  # also refuses NaN
        problems.append(f"max_share must be in (0, 1], got {raw_share!r}")

    # Verdict is an IntEnum, so True, 1 and 2 compare equal to HOLD/VIOLATION.
    if not isinstance(small_group, Verdict) or small_group not in SMALL_GROUP_VERDICTS:
        problems.append(
            f"on_small_group must be HOLD or VIOLATION, got {small_group!r}"
        )

    columns: tuple[str, ...] = ()
    if isinstance(raw_columns, frozenset | set | tuple | list):
        columns = tuple(raw_columns)
    else:
        problems.append(f"forbidden_columns must be a set or list, got {raw_columns!r}")
    if not all(isinstance(column, str) for column in columns):
        problems.append("forbidden_columns must contain only strings")

    return tuple(problems) or Policy(
        forbidden_columns=frozenset(str.__str__(column) for column in columns),
        min_group_size=k,
        max_share=share,
        on_small_group=small_group,
    )


def rebuilt_dataset(dataset: object) -> Dataset | str:
    """Rebuild the declaration, so its invariants hold even if it was changed.

    The rules must use the returned copy: the caller's object can answer
    differently from what was validated.
    """
    if not isinstance(dataset, Dataset):
        return f"not a Dataset: {type(dataset).__name__}"
    try:
        return Dataset(name=dataset.name, protected_entities=dataset.protected_entities)
    except (TypeError, ValueError) as error:
        return f"invalid dataset: {error}"
