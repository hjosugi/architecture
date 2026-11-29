"""Run the same HTTP acceptance cases against either backend and any booking style."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener


def request(base, method, path, body=None):
    opener = build_opener(ProxyHandler({}))
    data = None if body is None else json.dumps(body).encode()
    req = Request(base + path, data, {"Content-Type": "application/json"}, method=method)
    try:
        result = opener.open(req, timeout=15)
    except HTTPError as error:
        result = error
    with result as response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def contract(base):
    count = 0

    def expect(actual, expected):
        nonlocal count
        if actual != expected:
            raise AssertionError(f"check {count + 1}: expected {expected!r}; received {actual!r}")
        count += 1

    def http(method, path, body=None):
        return request(base, method, path, body)

    def book(slot, key, seats):
        return http("POST", f"/slots/{slot}/reservations", {"requestId": key, "seats": seats})

    def receipt(slot, key, seats, remaining):
        return (200, {"slot": slot, "requestId": key, "seats": seats, "remaining": remaining})

    def error(status, code):
        return (status, {"code": code})

    def total(slot, booked):
        expect(http("GET", f"/reports/{slot}"), (200, {"slot": slot, "booked": booked}))

    for name, remaining, limit in (("general", 8, 4), ("studio", 6, 2), ("last", 1, 1)):
        expect(http("GET", "/slots/" + name), (200, {"slot": name, "remaining": remaining, "groupLimit": limit}))
    expect(http("GET", "/slots/missing"), error(404, "unknown_slot"))
    expect(book("missing", "r", 1), error(404, "unknown_slot"))
    for value in (0, -1, 5):
        expect(book("general", "invalid", value), error(422, "invalid_group"))
    for value in (1.5, True, "2", None, 2147483648):
        expect(book("general", "invalid", value), error(400, "invalid_request"))
    for key in ("", "a b", "k" * 65):
        expect(book("general", key, 1), error(400, "invalid_request"))
    for data in ({}, {"requestId": "x", "seats": 1, "other": True}, []):
        expect(http("POST", "/slots/general/reservations", data), error(400, "invalid_request"))
    first = receipt("general", "group", 3, 5)
    expect(book("general", "group", 3), first)
    expect(book("studio", "group", 3), error(422, "invalid_group"))
    expect(book("studio", "group", 2), receipt("studio", "group", 2, 4))
    expect(book("general", "full-group", 4), receipt("general", "full-group", 4, 1))
    expect(book("general", "too-late", 2), error(409, "sold_out"))
    expect(book("general", "group", 3), first)
    expect(book("general", "group", 1), error(409, "key_conflict"))
    with ThreadPoolExecutor(max_workers=8) as pool:
        copies = list(pool.map(lambda _: book("studio", "one-intent", 1), range(8)))
        rivals = list(pool.map(lambda n: book("last", f"rival-{n}", 1), range(8)))
    expect(copies, [receipt("studio", "one-intent", 1, 3)] * 8)
    expect(sorted(status for status, _ in rivals), [200] + [409] * 7)
    expect([body for status, body in rivals if status == 409], [{"code": "sold_out"}] * 7)
    expect(http("GET", "/slots/last"), (200, {"slot": "last", "remaining": 0, "groupLimit": 1}))
    total("general", 0)
    expect(http("POST", "/reports/refresh"), (200, {"examined": 5}))
    for slot, booked in (("general", 7), ("studio", 3), ("last", 1)):
        total(slot, booked)
    expect(http("POST", "/reports/refresh"), (200, {"examined": 0}))
    total("studio", 3)
    path = "/catalog/notes/introduction"
    expect(http("GET", path), error(404, "unknown_note"))
    for note in ("first", "day one"):
        expect(http("PUT", path, {"note": note}), (200, {"slug": "introduction", "note": note}))
        expect(http("GET", path), (200, {"slug": "introduction", "note": note}))
    expect(http("GET", "/catalog/notes?q=one"), (200, [{"slug": "introduction", "note": "day one"}]))
    expect(http("GET", "/catalog/notes?q=one&after=introduction"), (200, []))
    expect(http("GET", "/catalog/notes?q=%25"), (200, []))
    expect(http("PUT", path, {"note": "a" * 241}), error(400, "invalid_request"))
    expect(http("DELETE", path), (204, None))
    expect(http("DELETE", path), (204, None))
    expect(http("GET", path), error(404, "unknown_note"))
    def cancel(order_id):
        return http("POST", f"/ticket-orders/{order_id}/cancel")

    expect(cancel("unlisted"), error(404, "unknown_order"))
    expect(cancel("shipped"), error(409, "already_shipped"))
    expect(cancel("recent"), (200, {"orderId": "recent", "refundYen": 1001}))
    with ThreadPoolExecutor(max_workers=4) as pool:
        cancellations = list(pool.map(lambda _: cancel("late"), range(4)))
    expect(cancellations, [(200, {"orderId": "late", "refundYen": 800})] * 4)
    expect(cancel("recent"), (200, {"orderId": "recent", "refundYen": 1001}))
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Requires a backend with a fresh demo database.")
    parser.add_argument("base")
    print(f"{contract(parser.parse_args().base)} HTTP checks passed")
