"use server";

import { readCancellation, type CancellationView } from "./result";

export async function cancelTicket(_previous: CancellationView, form: FormData): Promise<CancellationView> {
  const id = form.get("orderId");
  if (typeof id !== "string" || !/^[A-Za-z0-9_-]{1,64}$/.test(id)) {
    return { kind: "refused", message: "注文を選んでください。" };
  }
  try {
    const origin = process.env.BOOKING_API_URL || "http://127.0.0.1:8000";
    const response = await fetch(new URL(`/ticket-orders/${encodeURIComponent(id)}/cancel`, origin), {
      method: "POST", signal: AbortSignal.timeout(5000),
    });
    return readCancellation(id, response.status, await response.json());
  } catch {
    return { kind: "unknown", orderId: id };
  }
}
