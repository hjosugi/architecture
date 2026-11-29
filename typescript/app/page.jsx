import Link from "next/link";
import { randomUUID } from "node:crypto";
import BookingForm from "./booking-form";
import { loadSlot } from "../lib/backend.mjs";
import { slots } from "../lib/booking.mjs";

export const dynamic = "force-dynamic";

export default async function Page({ searchParams }) {
  const requested = (await searchParams).slot;
  const slot = typeof requested === "string" && Object.hasOwn(slots, requested) ? requested : "general";
  let availability;
  try { availability = await loadSlot(slot); } catch { /* Display a recoverable read error. */ }
  return (
    <main>
      <header><h1>研修の座席予約</h1></header>
      <nav aria-label="研修の選択">
        {Object.entries(slots).map(([id, title]) =>
          <Link key={id} href={`/?slot=${id}`} aria-current={id === slot ? "page" : undefined}>{title}</Link>)}
      </nav>
      <section>
        <h2>{slots[slot]}</h2>
        {availability
          ? <dl><div><dt>残席</dt><dd>{availability.remaining}<small>席</small></dd></div>
              <div><dt>1回の上限</dt><dd>{availability.groupLimit}<small>席</small></dd></div></dl>
          : <p role="alert">現在の残席を取得できません。接続を確認して再読み込みしてください。</p>}
        <BookingForm key={slot} slot={slot} initialKey={randomUUID()} />
      </section>
      <p><Link href="/dashboard">研修別の予約集計を見る</Link></p>
      <p><Link href="/cancellations">教材注文を取り消す</Link></p>
    </main>
  );
}
