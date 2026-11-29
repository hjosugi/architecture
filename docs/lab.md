# 実験手順とコードの読み方

出発点はリポジトリのルート。JDK 21、Maven 3.9、Python 3.12、Node.js 24で検証する。予約APIはSpringとFastAPIのどちらかを選ぶ。FastAPIの予約サービスと独立決済シミュレーターは別アプリで、それぞれ自分のDBファイルを使う。

## 1. 同じ予約を4方式で比較する

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r python/api/requirements.txt
```

仮想環境を有効にしたまま、リポジトリルートから次のテストを実行する。

```bash
(cd python/api && python -m unittest discover -s tests -v)
python qa/verify.py python
mvn -f java/pom.xml package
python qa/verify.py java
```

`qa/verify.py`は空きポートと一時DBを用意し、各バックエンドを実プロセスで起動する。4方式が同じ54件のHTTP検査を通る。両言語で計432件の検査となる。同じ検査を8構成に適用した数である。並行要求は1検査内で複数送るので、実際のHTTP要求数とは異なる。[共通シナリオ](https://github.com/hjosugi/architecture/blob/main/qa/contract.py)

手動で実行する場合は、いずれかのバックエンドを別ターミナルで起動する。

```bash
(cd python/api && BOOKING_STYLE=functional python -m uvicorn app:app --host 127.0.0.1 --port 8000)
```

```bash
(cd java && BOOKING_STYLE=aggregate java -jar target/designs-1.0.0.jar)
```

FastAPIは8000、Springは8080を使う。どちらも既定でローカル待ち受けとなる。PythonのDBパスは`BOOKING_DB`、SpringのH2 URLは`BOOKING_JDBC_URL`で変更できる。データは再起動後も維持される。初期状態で試すには新しいファイル名を指定する。

```bash
curl -s http://127.0.0.1:8000/slots/studio
curl -s -H 'Content-Type: application/json' -d '{"requestId":"demo-01","seats":2}' http://127.0.0.1:8000/slots/studio/reservations
curl -s http://127.0.0.1:8000/reports/studio
curl -s -X POST http://127.0.0.1:8000/reports/refresh
curl -s http://127.0.0.1:8000/reports/studio
```

新しいDBで予約前は残席6・1回の上限2。2席予約すると残席4、集計は更新前0席・更新後2席。同じ受付番号と席数を再送すると最初の成功応答を返し、変更後の残席からさらに2席を引かない。

## 2. ユースケース記述から契約テストへ

| アクター・目的 | 前提・入力 | 観測できる結果・担当 |
| --- | --- | --- |
| 参加者が3席予約 | 一般研修は残席8・上限4、少人数研修は残席6・上限2 | 一般は200で残席5。少人数は422 `invalid_group`。この差が「一律4席→研修別上限」という仕様変更の受入例 |
| 参加者が二度クリック | 同一研修・同じrequestId・同じ席数を8並列送信 | 8応答が同じ受付内容。予約・減算・Outboxは1件 |
| 異なる2人以上が最後の1席を希望 | 同じ研修に異なるrequestIdを8並列送信 | 成功1件、残り7件は409 `sold_out` |
| 同じ受付番号で人数が変わる | 成功済みのrequestIdで別の席数を送る | 409 `key_conflict`。一意キーは研修ごとなので別の研修では再利用可能 |
| 受付後に入力内容を確認 | 別予約が入り、現在残席が変化した後に最初の予約を再送 | 最初に返した`remaining`を復元。現在値はGETで取得 |
| 案内担当者が注意書きを変更 | PUT /catalog/notes/{slug} | SQLで保存。GETで取得、DELETEは再実行可。一覧は`?q=one&after=abc`の部分一致とslugカーソル。1ページ20件 |
| 担当者が予約数を集計 | 予約成立後、投影は未実行 | POST /reports/refreshで最大100件反映。再実行しても加算しない。未登録の研修キーのレポートは0 |
| 注文者が教材を購入 | 在庫・注文・独立決済・発送・通知が参加 | 決済不明なら引当を保持。承認時に発送予定、否決時に引当解放。[checkoutの試験](https://github.com/hjosugi/architecture/blob/main/qa/checkout_recovery.py) |

業務の上限違反は422、在庫・受付キー衝突は409、無効なJSON項目・型は400、存在しない研修は404。Springは研修行に`SELECT … FOR UPDATE`、SQLiteは`BEGIN IMMEDIATE`を使う。SQLiteでは異なる研修への書き込みも直列化されるので、高い並行性能をこの比較から推定できない。

**仕様をもう一度変えてみる。** 「少人数研修だけ3席まで」にするなら、既存DBでは所有モジュールの移行SQL `UPDATE slots SET group_limit=3 WHERE slot='studio'`を実行する。新規DBは各初期化SQLのstudio行を変更する。4方式は上限を研修データから受け取るので、HTTP/決済/通知の実装には変更が及ばない。一方で「同一参加者は1日通算4席」なら、参加者ID・日付と時間帯の定義・別研修をまたぐロックまたは一意制約が必要になる。現在の集約と受付キーだけでは表現できない。機能をまたぐ制約は境界を見直すきっかけになる。

## 3. Next.jsで予約し、ダッシュボードで集計を見る

```bash
cd typescript
npm ci
npm test
npm run build
BOOKING_API_URL=http://127.0.0.1:8000 npm start
```

ブラウザーで [座席予約](http://127.0.0.1:3000/) と [研修別集計](http://127.0.0.1:3000/dashboard) を開く。Springを選ぶ場合はURLのポートを8080に変える。SSRがバックエンドへ直接GETし、Server ActionがPOSTする。少人数研修で2席予約した後、集計画面で更新すると「0席→2席」を確認できる。

| 境界 | コードが担当するもの | 利点・代価 |
| --- | --- | --- |
| Server Component | 研修と集計の取得。残席は`cache: "no-store"` | ブラウザーにバックエンドの接続先を配らずに済む。表示ごとに読み取りの待ち時間が生じる |
| Client Component | フォームの送信中状態、エラー、同じ受付番号で再送するUI | 入力操作を保てる。業務の上限を画面へ複製すると、バックエンドと不整合になる |
| Server Action / BFF | 入力形状の検証、固定したホストへの送信、日本語メッセージへの変換 | 画面に合うAPIを作れる。タイムアウト後に新しいキーを生成すると二重予約の恐れがある |
| Spring / FastAPI | 研修別上限、残席、受付の冪等性、投影イベントのDBコミット | UI以外の入口も同じ規則を使える。HTTP失敗時の意味を明示する必要がある |

通信結果が不明なときは同じフォーム内で受付番号と席数を保持する。ページ再読み込みや別端末をまたいで未確認操作を引き継ぐUXは本サンプルの範囲外。ローカル実験用に認証・利用者別の認可を省いている。公開サービスで使う場合はNext.jsのServer ActionとAPI双方で権限を検証する。[Next.jsのServer Functions](https://nextjs.org/docs/app/getting-started/mutating-data)

ブラウザーE2Eは新規DBと一時ポートでAPI・Next.jsを起動・終了する。リポジトリルートでPython仮想環境を有効化し、SpringのJARとNext.jsのビルドを用意した後に実行する。

```bash
cd typescript
npx playwright install chromium
npm run test:e2e
UI_BACKEND=java npm run test:e2e
```

既存の対応Chromiumを使う場合は実行ファイルを`CHROMIUM_PATH`に指定できる。Pythonは`PYTHON`で指定できる。[E2Eテスト](https://github.com/hjosugi/architecture/blob/main/typescript/test/web-e2e.mjs)

## 4. 決済・在庫・配送・通知を実際に組み合わせる

```bash
python qa/checkout_recovery.py
```

SpringのJARとPython仮想環境があれば、独立決済プロセス、Springアプリ、2つの一時DBをテスト自身が用意する。応答喪失→両プロセス再起動→同一IDで4並列再送を行い、請求件数・在庫数・発送予定・通知・支払集計まで確認する。否決と在庫不足も通す。

手動ならSpringを8080で起動し、別ターミナルで決済サービスを起動する。`SIMULATE_LOST_REPLY=1`を設定すると新規の請求結果を保存した直後だけ503を返す。

```bash
(cd python/payment-provider && SIMULATE_LOST_REPLY=1 python -m uvicorn app:app --host 127.0.0.1 --port 8091)
```

```bash
curl -s -X PUT -H 'Content-Type: application/json' -d '{"units":2,"unitYen":4800}' http://127.0.0.1:8080/checkouts/first
curl -s http://127.0.0.1:8080/checkouts/first
curl -s -X POST http://127.0.0.1:8080/checkouts/first/resume
curl -s http://127.0.0.1:8080/shipments/first
curl -s http://127.0.0.1:8080/notifications/first
```

在庫の初期値は教材キット12個。10個以上の注文は小計の10%を円単位で切り捨てて値引きする。模擬決済は請求額10万円以下を承認し、それを超えると否決する。ここでの単価はテスト用の入力である。実ECではサーバー側の見積・商品台帳の価格を使う。直接作成した注文では`PUT /orders/{id}`、`POST …/confirm`、`POST …/pay`、`POST …/cancel`で遷移を試せる。checkout所有の注文は`co_`で始まり、外部の注文操作による上書きを防ぐ。

## 5. 何のテストが何を保証するか

| 検証 | 観察すること | 限界 |
| --- | --- | --- |
| 両バックエンドの共通HTTP契約 | ルールの同値性、エラー形式、競合時の在庫・再送、読み取り側への反映 | 本番DBの分離レベルや負荷分布は別途評価する |
| Pythonの障害注入 | Outbox書き込み失敗時に予約全体がロールバック。集計適用後・送達確認前に停止しても二重計上しない | テストはローカルDBでの障害・再接続 |
| Springのモジュール検証・リスナー再送 | 禁止された型依存の検出。投影先の書き込みを意図的に失敗させ、Registry経由で再送する | 通常の同期イベントログは永続配信されない |
| ブラウザーとServer Action | 実フォームから席数を送信し残席が更新され、集計画面の明示更新で投影が追い付く | ローカルChromiumでの経路 |
| 別プロセスの決済 | 先方では成功・呼び元では不明という状態からの再開、在庫解放、同じ請求キー | 実決済・実物流との契約、期限切れ・返金・自動照合は実装対象外 |

実務のバッチに置き換えるなら、「1レコードの変換・集計規則」は純粋関数に、「ファイル取得・チェックポイント・書き込み」はShellに、「再実行時の重複防止」は永続層に置くと、同じ整理が使える。変換ルールの変更と、失敗したジョブの再開を別々に試験できる。

## 6. 両言語で同じ教材注文を取り消す

`POST /ticket-orders/late/cancel` は `{"orderId":"late","refundYen":800}`。新規DBでは `recent` が1,001円、`shipped` は409。注文の所有境界は教材取消用の台帳で、既存の外部決済付き `/checkouts` とは別の取引である。時刻はサーバー側で読み、フォームから金額と時刻を受け取らない。並行再送とHTTP形式は共通契約に含まれる。[Java](languages/java.md)・[Python](languages/python.md)・[Next.js](languages/typescript.md)

## 検証記録

2026年11月29日、Spring Boot 4.2.0、Spring Modulith 2.2.0、FastAPI 0.165.0、Next.js 16.4.6で実行。Javaの8テスト、Pythonの7テスト（うち1件で54履歴）、Next.jsの5ユニットテスト、2バックエンド×4方式の共通HTTP契約、両バックエンドへのブラウザーE2E、独立決済を含むプロセス再起動テストを通した。テスト用に起動したサーバーは各実験終了時に停止する。
