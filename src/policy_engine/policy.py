"""Policy validation: an invalid policy must never let a result through."""

import math

from policy_engine.types import Dataset, Policy, Verdict

SMALL_GROUP_VERDICTS = frozenset({Verdict.HOLD, Verdict.VIOLATION})


def validated_policy(policy: object) -> Policy | tuple[str, ...]:
    """Copy the policy and validate the copy; returns it, or its problems.

    Each field is read once, so the rules use exactly what was validated.
    """
    if not isinstance(policy, Policy):
        return (f"not a Policy: {type(policy).__name__}",)
    policy = Policy(
        forbidden_columns=policy.forbidden_columns,
        min_group_size=policy.min_group_size,
        max_share=policy.max_share,
        on_small_group=policy.on_small_group,
    )
    problems: list[str] = []
    k = policy.min_group_size
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        problems.append(f"min_group_size must be an integer >= 1, got {k!r}")
    share = policy.max_share
    if (
        isinstance(share, bool)
        or not isinstance(share, int | float)
        or not math.isfinite(share)
        or not 0 < share <= 1
    ):
        problems.append(f"max_share must be in (0, 1], got {share!r}")
    small_group = policy.on_small_group
    # Verdict is an IntEnum, so True, 1 and 2 compare equal to HOLD/VIOLATION.
    if not isinstance(small_group, Verdict) or small_group not in SMALL_GROUP_VERDICTS:
        problems.append(
            f"on_small_group must be HOLD or VIOLATION, got {small_group!r}"
        )
    columns = policy.forbidden_columns
    if not isinstance(columns, frozenset | set | tuple | list) or not all(
        isinstance(column, str) for column in columns
    ):
        problems.append(f"forbidden_columns must be column names, got {columns!r}")
    return tuple(problems) or policy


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
