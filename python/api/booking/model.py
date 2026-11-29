from dataclasses import dataclass


class Rejected(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Reserve:
    slot: str
    request_id: str
    seats: int


@dataclass(frozen=True)
class Receipt:
    slot: str
    requestId: str
    seats: int
    remaining: int
