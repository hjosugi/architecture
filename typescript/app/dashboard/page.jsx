import Link from "next/link";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { loadReport, refreshReport } from "../../lib/backend.mjs";
import { slots } from "../../lib/booking.mjs";

export const dynamic = "force-dynamic";

async function refresh() {
  "use server";
  try {
    await refreshReport();
  } catch {
    redirect("/dashboard?error=refresh");
  }
  revalidatePath("/dashboard");
  redirect("/dashboard");
}

export default async function Dashboard({ searchParams }) {
  const failed = (await searchParams).error === "refresh";
  let rows;
  try { rows = await Promise.all(Object.keys(slots).map(loadReport)); } catch { /* Keep retry available. */ }
  return <main>
    <header><h1>研修別の予約集計</h1></header>
    <nav><Link href="/">座席予約に戻る</Link></nav>
    <section>
      <p>集計に反映された予約席数です。1回の更新で最大100件の予約を反映します。</p>
      {rows ? <table><thead><tr><th>研修</th><th>予約済み</th></tr></thead>
        <tbody>{rows.map(row => <tr key={row.slot}><th scope="row">{slots[row.slot]}</th>
          <td>{row.booked}席</td></tr>)}</tbody></table> : <p role="alert">集計の読み込みに失敗しました。</p>}
      {failed && <p role="alert">集計を更新できませんでした。再試行できます。</p>}
      <form action={refresh}><button>集計を更新</button></form>
    </section>
  </main>;
}
