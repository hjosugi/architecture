"use client";

import { useActionState } from "react";
import { reserve } from "./actions";

export default function BookingForm({ slot, initialKey }) {
  const [state, action, pending] = useActionState(reserve, { key: initialKey, message: "" });
  return (
    <form action={action}>
      <input type="hidden" name="slot" value={slot} />
      <input type="hidden" name="requestId" value={state.key} />
      <label htmlFor="seats">予約する席数</label>
      <input key={state.retrySeats == null ? state.key : "retry"} id="seats" name="seats"
        type="number" min="1" step="1" required defaultValue={state.retrySeats ?? 1}
        readOnly={state.retrySeats != null} />
      <button disabled={pending}>
        {pending ? "送信中…" : state.retrySeats != null ? "同じ予約を再送" : "予約する"}
      </button>
      <div aria-live="polite" role="status">
        {state.message && <p>{state.message}</p>}
        {state.receipt && <p className="receipt">受付番号 <code>{state.receipt.requestId}</code></p>}
      </div>
    </form>
  );
}
