"""Shared types. Contributions and reasons never reach the analyst."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import IntEnum
from typing import Literal, Self

Stat = Literal["count", "sum", "mean"]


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
            key=tuple(sorted(key.items())),
            value=value,
            stat=stat,
            contributions=tuple(
                sorted(
                    (entity, ident, part)
                    for entity, parts in contributions.items()
                    for ident, part in parts.items()
                )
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

    @classmethod
    def of(cls, name: str, protected_entities: Mapping[str, str]) -> Self:
        """Build from entity type -> id column, e.g. {"person": "person_id"}."""
        return cls(
            name=name, protected_entities=tuple(sorted(protected_entities.items()))
        )

    def entity_types(self) -> frozenset[str]:
        return frozenset(entity for entity, _ in self.protected_entities)


@dataclass(frozen=True)
class Reason:
    rule: str
    row: int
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
