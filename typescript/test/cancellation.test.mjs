import test from "node:test";
import assert from "node:assert/strict";
import { readCancellation } from "../app/cancellations/result.ts";

test("uses the backend receipt including a zero-yen credit", () => {
  assert.deepEqual(readCancellation("late", 200, {orderId: "late", refundYen: 0}),
    {kind: "credited", orderId: "late", refundYen: 0});
});

test("an invalid or mismatched receipt leaves the outcome unknown", () => {
  for (const body of [null, {}, {orderId: "other", refundYen: 800}, {orderId: "late", refundYen: -1}]) {
    assert.deepEqual(readCancellation("late", 200, body), {kind: "unknown", orderId: "late"});
  }
  assert.equal(readCancellation("late", 503, {code: "unknown_order"}).kind, "unknown");
  assert.equal(readCancellation("shipped", 409, {code: "already_shipped"}).kind, "refused");
});
