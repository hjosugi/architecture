import test from "node:test";
import assert from "node:assert/strict";
import { submitReservation } from "../lib/booking.mjs";

function fields(seats = "2") {
  return new Map([["slot", "studio"], ["requestId", "test-id"], ["seats", seats]]);
}

test("sends one command and rotates the key after confirmation", async () => {
  const result = await submitReservation(fields(), {
    send: async (slot, body) => {
      assert.deepEqual(body, { requestId: "test-id", seats: 2 });
      return Response.json({ slot, ...body, remaining: 4 });
    },
    newKey: () => "next",
  });
  assert.equal(result.key, "next");
  assert.equal(result.receipt.remaining, 4);
});

test("timeout or a 5xx response keeps the exact retry intent", async () => {
  for (const send of [async () => { throw new Error("timeout"); }, async () => Response.json({}, {status: 503})]) {
    const result = await submitReservation(fields(), { send, newKey: () => "unused" });
    assert.equal(result.key, "test-id");
    assert.equal(result.retrySeats, 2);
  }
});

test("rejects malformed input before sending and relays the domain refusal", async () => {
  const send = async () => Response.json({code: "sold_out"}, {status: 409});
  const invalid = await submitReservation(fields("2.5"), {send: assert.fail, newKey: () => "unused"});
  assert.match(invalid.message, /整数/);
  const refused = await submitReservation(fields(), {send, newKey: () => "unused"});
  assert.match(refused.message, /残っていません/);
});
