"""Shared types. Contributions and reasons never reach the analyst."""

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import IntEnum
from typing import Literal, Self, get_args

Stat = Literal["count", "sum", "mean"]
STATS: frozenset[str] = frozenset(get_args(Stat))


# Messages name the field and the type, never the value: they can end up in
# a Reason, and a value here may be a contributor's id or part.
#
# Both return plain builtins: a subclass can answer comparisons falsely, so
# it must not reach the rules.


def _finite(number: object, what: str) -> float:
    if isinstance(number, bool) or not isinstance(number, int | float):
        raise TypeError(f"{what} must be a number, got {type(number).__name__}")
    plain = float(number)
    if not math.isfinite(plain):
        raise ValueError(f"{what} must be finite")
    return plain


def _text(item: object, what: str) -> str:
    if not isinstance(item, str):
        raise TypeError(f"{what} must be a string, got {type(item).__name__}")
    return str.__str__(item)  # str(item) would call an overridden __str__


def _pairs(items: Iterable[tuple[str, str]], what: str) -> tuple[tuple[str, str], ...]:
    pairs = tuple(sorted((_text(a, what), _text(b, what)) for a, b in items))
    names = [a for a, _ in pairs]
    if len(names) != len(set(names)):
        raise ValueError(f"duplicate name in {what}: {names}")
    return pairs


class Verdict(IntEnum):
    """Ordered by severity, so max() over verdicts gives the worst."""

    SAFE = 0
    HOLD = 1
    VIOLATION = 2


@dataclass(frozen=True)
class Cell:
    key: tuple[tuple[str, str], ...]
    value: float
    stat: Stat
    contributions: tuple[tuple[str, str, float], ...]

    def __post_init__(self) -> None:
        """Normalise to sorted tuples and refuse what would make a check fail open."""
        stat = _text(self.stat, "stat")
        if stat not in STATS:
            raise ValueError(f"stat must be one of {sorted(STATS)}")
        contributions = tuple(
            sorted(
                (
                    _text(entity, "entity type"),
                    _text(ident, "id"),
                    _finite(part, "part"),
                )
                for entity, ident, part in self.contributions
            )
        )
        ids = [(entity, ident) for entity, ident, _ in contributions]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate (entity type, id) in contributions")
        object.__setattr__(self, "key", _pairs(self.key, "key"))
        object.__setattr__(self, "value", _finite(self.value, "value"))
        object.__setattr__(self, "stat", stat)
        object.__setattr__(self, "contributions", contributions)

    @classmethod
    def of(
        cls,
        key: Mapping[str, str],
        value: float,
        stat: Stat,
        contributions: Mapping[str, Mapping[str, float]],
    ) -> Self:
        """Build a cell from mappings: entity type -> id -> summed part."""
        return cls(
            key=tuple(key.items()),
            value=value,
            stat=stat,
            contributions=tuple(
                (entity, ident, part)
                for entity, parts in contributions.items()
                for ident, part in parts.items()
            ),
        )

    def entities(self) -> frozenset[str]:
        return frozenset(entity for entity, _, _ in self.contributions)

    def n(self, entity: str) -> int:
        return sum(1 for e, _, part in self.contributions if e == entity and part != 0)

    def largest_share(self, entity: str) -> float:
        parts = [abs(part) for e, _, part in self.contributions if e == entity]
        total = sum(parts)
        return max(parts) / total if total else 0.0


@dataclass(frozen=True)
class Result:
    columns: tuple[str, ...]
    cells: tuple[Cell, ...]

    def __post_init__(self) -> None:
        """A string is iterable: left alone, rule 1 would see single letters."""
        if isinstance(self.columns, str):
            raise TypeError("columns must be a sequence of names, not one string")
        columns = tuple(_text(column, "column") for column in self.columns)
        if len(columns) != len(set(columns)):
            raise ValueError(f"duplicate column in {columns}")
        object.__setattr__(self, "columns", columns)
        object.__setattr__(self, "cells", tuple(self.cells))


@dataclass(frozen=True)
class Policy:
    forbidden_columns: frozenset[str]
    min_group_size: int
    max_share: float
    on_small_group: Verdict


@dataclass(frozen=True)
class Dataset:
    name: str
    protected_entities: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        entities = _pairs(self.protected_entities, "protected entities")
        if not entities:
            raise ValueError("a dataset must declare at least one protected entity")
        object.__setattr__(self, "protected_entities", entities)

    @classmethod
    def of(cls, name: str, protected_entities: Mapping[str, str]) -> Self:
        """Build from entity type -> id column, e.g. {"person": "person_id"}."""
        return cls(name=name, protected_entities=tuple(protected_entities.items()))

    def entity_types(self) -> frozenset[str]:
        return frozenset(entity for entity, _ in self.protected_entities)


@dataclass(frozen=True)
class Reason:
    """Why a rule fired. row is the cell's index, or None for the whole result."""

    rule: str
    row: int | None
    verdict: Verdict
    detail: str


@dataclass(frozen=True)
class AnalystView:
    verdict: Verdict


@dataclass(frozen=True)
class Decision:
    """The data owner's view: the verdict and every reason."""

    verdict: Verdict
    reasons: tuple[Reason, ...]

    def for_analyst(self) -> AnalystView:
        return AnalystView(verdict=self.verdict)
