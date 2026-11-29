from collections.abc import Callable
from typing import Protocol

from .model import Receipt, Reserve

Decision = Callable[[int, int, int], int]


class BookingPort(Protocol):
    def reserve_once(self, command: Reserve, decision: Decision) -> Receipt: ...


def handler(port: BookingPort, decision: Decision) -> Callable[[Reserve], Receipt]:
    def reserve(command: Reserve) -> Receipt:
        return port.reserve_once(command, decision)

    return reserve
