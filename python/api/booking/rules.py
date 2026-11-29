from dataclasses import dataclass

from .model import Rejected


def lite(remaining: int, limit: int, seats: int) -> int:
    if not 1 <= seats <= limit:
        raise Rejected("invalid_group")
    if seats > remaining:
        raise Rejected("sold_out")
    return remaining - seats


@dataclass
class WorkshopSlot:
    remaining: int
    limit: int

    def reserve(self, seats: int) -> None:
        if not 1 <= seats <= self.limit:
            raise Rejected("invalid_group")
        if seats > self.remaining:
            raise Rejected("sold_out")
        self.remaining -= seats


def aggregate(remaining: int, limit: int, seats: int) -> int:
    slot = WorkshopSlot(remaining, limit)
    slot.reserve(seats)
    return slot.remaining


@dataclass(frozen=True)
class Reserved:
    remaining: int


@dataclass(frozen=True)
class Refused:
    reason: str


@dataclass(frozen=True)
class GroupSize:
    seats: int

    def __post_init__(self):
        if self.seats < 1:
            raise ValueError("Group size must be positive")


def validate_group(seats: int, limit: int) -> GroupSize | Refused:
    return GroupSize(seats) if 1 <= seats <= limit else Refused("invalid_group")


def allocate(remaining: int, group: GroupSize) -> Reserved | Refused:
    if group.seats > remaining:
        return Refused("sold_out")
    return Reserved(remaining - group.seats)


def decide(remaining: int, limit: int, seats: int) -> Reserved | Refused:
    group = validate_group(seats, limit)
    return group if isinstance(group, Refused) else allocate(remaining, group)


def functional(remaining: int, limit: int, seats: int) -> int:
    outcome = decide(remaining, limit, seats)
    if isinstance(outcome, Refused):
        raise Rejected(outcome.reason)
    return outcome.remaining
