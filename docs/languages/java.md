> このページはリポジトリの [`java/README.md`](https://github.com/hjosugi/architecture/blob/main/java/README.md) をサイト用に整形したものです。

# Java / Springで設計する

案内文を編集するだけなら、HTTP入力とSQLが並んでいる方が変更箇所を見つけやすい。一方、既払い注文の取消には「発送後は拒否」「24時間で返金率が変わる」「再送しても同額」という別々の仕様がある。この例では取消だけが専用のUseCaseを持つ。

## 同じリポジトリに異なる構成を置く

| 業務 | Javaの入口 | この形にした理由と代価 |
| --- | --- | --- |
| 案内文の編集・検索 | [Notes.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/catalog/Notes.java) | 小さなTransaction ScriptをJdbcClientで書く。SQLやルーティングを変えたら実DBを通して確かめる |
| 予約の確定 | [ReserveSeats.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/booking/internal/ReserveSeats.java)・[Rules.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/booking/internal/Rules.java) | 同じHTTPで手続き・小さな規則・集約・FCISを比較できる。関数の正しさと残席の同時更新は別々に試験する |
| 既払いの教材注文を取り消す | [CancelTicketOrder.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/tickets/cancel/CancelTicketOrder.java)・[CancellationPolicy.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/tickets/cancel/CancellationPolicy.java) | 一つの取引の判断と台帳更新を分ける。呼び出し元は注文IDだけを渡す |
| 外部決済を含む注文確定 | [CheckoutProcess.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/checkout/CheckoutProcess.java)・[PaymentGateway.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/orders/internal/PaymentGateway.java) | 進捗と決済キーが再開に必要になる。タイムアウトを即時否決にすると課金済みの注文が失われる |
| モジュール境界 | [package-info.java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/checkout/package-info.java)・[ModuleTest.java](https://github.com/hjosugi/architecture/blob/main/java/src/test/java/designs/ModuleTest.java) | Spring Modulithで許可した型依存をビルド時に検証する。SQLの所有者は別途レビューする |

## 取消だけをUseCaseにする

HTTPからの経路は `TicketCancellationHttp → CancelTicketOrder.execute(id) → CancellationPolicy.decide(order, now)`。公開Facadeを追加するのは、他機能に安定した入口を提供する必要が出たときでよい。今回の3クラスは同じJavaパッケージにあり、他モジュールに公開する型はない。

`Order`は状態・注文額・注文時刻を持つrecord。結果はsealed interfaceで `Approve(refundYen)`、`Reject(reason)`、`AlreadyCancelled`のいずれかを返す。列挙済みの状態に対するswitchにはdefaultを置かず、状態を増やしたときに不足する処理をコンパイルで見つける。recordが提供する不変性は浅いので、可変コレクションを持つ場合は防御的コピーが要る。[JDK 21のパターンマッチ](https://docs.oracle.com/en/java/javase/21/language/pattern-matching-switch-expressions-and-statements.html)・[2026年のProject Amber設計ノート紹介](https://inside.java/2026/01/27/beyond-records/)

| 状況 | 処理とテスト |
| --- | --- |
| 1,001円の未発送注文、24時間に1ナノ秒足りない | 全額1,001円。recordとInstantを直接作ってJUnitで比較する |
| ちょうど24時間 / 1円の注文 | 80%を1円単位で切り捨て、800円 / 0円。掛け算はlongで行う |
| 発送済み / 注文より前の評価時刻 | 理由を持つ拒否。台帳を更新しない |
| 取消済み、日をまたいで再送 | UseCaseが最初の台帳行から金額を復元。再計算すると24時間を越えた際に金額が変わる |

教材の返金方法はストアクレジット。注文行を `FOR UPDATE` でロックし、台帳挿入と取消済みへの更新を同じローカルトランザクションで行う。二重付与は台帳の注文ID主キーでも防ぐ。カード会社への返金なら外部処理の結果不明が起こるので、別DBを持つcheckoutの再送実験を併読すると違いが分かる。[純粋なJUnitテスト](https://github.com/hjosugi/architecture/blob/main/java/src/test/java/designs/tickets/cancel/CancellationPolicyTest.java)・[外部決済の再開テスト](https://github.com/hjosugi/architecture/blob/main/qa/checkout_recovery.py)

## 再現する

リポジトリルートでJDK 21とMavenを使う。1行目は単体・統合・境界の検査、2行目はH2を使った実APIの検査である。

```bash
mvn -f java/pom.xml package
python qa/verify.py java
```

手動で試す場合は `java -jar java/target/designs-1.0.0.jar` で起動し、別端末で次を実行する。新規DBの `late` は25時間経過した1,001円の注文で、2回実行しても返金額は800円。

```bash
curl -s -X POST http://127.0.0.1:8080/ticket-orders/late/cancel
```
