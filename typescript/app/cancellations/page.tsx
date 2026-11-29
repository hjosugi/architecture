import Link from "next/link";
import CancellationForm from "./form";

export default function Page() {
  return <main>
    <header><h1>教材注文の取消</h1></header>
    <section><p>教材代は各1,001円です。未発送の注文を取り消すと、返金額がストアクレジットに記録されます。</p>
      <CancellationForm />
    </section>
    <p><Link href="/">座席予約に戻る</Link></p>
  </main>;
}
