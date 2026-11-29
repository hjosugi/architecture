from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import assert_never


class State(StrEnum):
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class Order:
    state: State
    paid_yen: int
    placed_at: datetime


@dataclass(frozen=True)
class Approve:
    refund_yen: int


@dataclass(frozen=True)
class Reject:
    code: str


@dataclass(frozen=True)
class AlreadyCancelled:
    pass


def decide(order: Order, now: datetime) -> Approve | Reject | AlreadyCancelled:
    match order.state:
        case State.CANCELLED:
            return AlreadyCancelled()
        case State.SHIPPED:
            return Reject("already_shipped")
        case State.PAID:
            age = now - order.placed_at
            if age < timedelta(0):
                return Reject("clock_before_order")
            return Approve(order.paid_yen if age < timedelta(days=1) else order.paid_yen * 4 // 5)
    assert_never(order.state)
