export const slots = { general: "一般研修", studio: "少人数研修", last: "個別研修" };

const messages = {
  invalid_group: "この研修の1回あたりの予約上限を確認してください。",
  sold_out: "希望する席数が残っていません。",
  key_conflict: "この受付番号は別の席数で使用済みです。",
  unknown_slot: "研修が見つかりません。",
  invalid_request: "入力を確認してください。",
};

export async function submitReservation(form, { send, newKey }) {
  const slot = form.get("slot");
  const key = form.get("requestId");
  const quantity = form.get("seats");
  if (typeof key !== "string" || !/^[A-Za-z0-9_-]{1,64}$/.test(key)
      || typeof slot !== "string" || !Object.hasOwn(slots, slot)) {
    return { key: newKey(), message: messages.invalid_request };
  }
  if (typeof quantity !== "string" || !/^[0-9]+$/.test(quantity)
      || !Number.isSafeInteger(Number(quantity)) || Number(quantity) > 2147483647) {
    return { key, message: "席数を整数で入力してください。" };
  }
  const seats = Number(quantity);
  try {
    const response = await send(slot, { requestId: key, seats });
    const result = await response.json();
    if (response.ok && result.slot === slot && result.requestId === key
        && result.seats === seats && Number.isInteger(result.remaining) && result.remaining >= 0) {
      return { key: newKey(), receipt: result, message: `${seats}席を予約しました。` };
    }
    if (response.status >= 400 && response.status < 500 && Object.hasOwn(messages, result.code)) {
      return { key: result.code === "key_conflict" ? newKey() : key, message: messages[result.code] };
    }
  } catch {
    // A lost response may follow a committed booking. Reuse the exact command.
  }
  return { key, retrySeats: seats, message: "結果を確認できませんでした。同じ受付番号と席数で再送できます。" };
}
