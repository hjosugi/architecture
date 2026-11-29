"use client";

import { useActionState } from "react";
import { cancelTicket } from "./actions";
import type { CancellationView } from "./result";

function outcome(view: CancellationView): string {
  switch (view.kind) {
    case "idle": return "";
    case "credited": return `注文 ${view.orderId} の返金額は ${view.refundYen.toLocaleString("ja-JP")}円です。ストアクレジット台帳に記録しました。`;
    case "refused": return view.message;
    case "unknown": return `注文 ${view.orderId} の結果を確認できませんでした。同じ注文を再送できます。`;
  }
}

export default function CancellationForm() {
  const [state, submit, pending] = useActionState(cancelTicket, { kind: "idle" });
  return <form action={submit}>
    <label htmlFor="orderId">教材注文</label>
    <select id="orderId" name="orderId" defaultValue="late">
      <option value="recent">recent · 新規DBの作成時に注文後1時間</option>
      <option value="late">late · 注文から24時間経過</option>
      <option value="shipped">shipped · 発送済み</option>
    </select>
    <button disabled={pending}>{pending ? "処理中…" : "注文を取り消す"}</button>
    <p role="status">{outcome(state)}</p>
  </form>;
}
