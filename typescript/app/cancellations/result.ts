export type CancellationView =
  | { kind: "idle" }
  | { kind: "credited"; orderId: string; refundYen: number }
  | { kind: "refused"; message: string }
  | { kind: "unknown"; orderId: string };

export function readCancellation(orderId: string, status: number, payload: unknown): CancellationView {
  if (typeof payload === "object" && payload !== null) {
    if (status === 200 && "orderId" in payload && payload.orderId === orderId
        && "refundYen" in payload && typeof payload.refundYen === "number"
        && Number.isSafeInteger(payload.refundYen) && payload.refundYen >= 0) {
      return { kind: "credited", orderId, refundYen: payload.refundYen };
    }
    if (status === 409 && "code" in payload && payload.code === "already_shipped") {
      return { kind: "refused", message: "発送済みの注文は取り消せません。" };
    }
    if (status === 404 && "code" in payload && payload.code === "unknown_order") {
      return { kind: "refused", message: "注文が見つかりません。" };
    }
  }
  return { kind: "unknown", orderId };
}
