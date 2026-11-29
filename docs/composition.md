# 複数の機能を組み合わせる設計

「注文確定」は顧客の目的であり、「注文」「在庫」「決済」「配送」はそれぞれが判断とデータを持つ能力である。注文確定の仕様に「何を待ち、どこから再開し、いつ在庫を解放するか」が存在するなら、その判断を持つ`checkout`を機能として置く。別機能のデータを一度表示するだけなら、専用の読み取りクエリで足りる。

## 分割・合成・カプセル化を別々に決める

| 設計手法 | 何を決めるか・実装例 | 利点 | 欠点・失敗例 |
| --- | --- | --- | --- |
| Functional Decomposition | 「教材を購入する」→準備・在庫確保・支払い・発送という機能木を描く。各工程はCheckoutProcessで確認できる | 要件の漏れを発見しやすい | 木をそのままパッケージにすると、在庫確保が購入・取消の両方に現れる。共通の能力には一人の所有者を決める |
| Business Capability Decomposition | 在庫が引当量・解放を、配送が発送予定を所有する | 組織や複数のユースケースをまたいでも責任が分かる | 業務能力を細分化するほど横断調整が増える。能力とデプロイ単位は別に決める |
| Strategic DDD / Context Map | 注文側の`PAID`、決済先の`APPROVED`、配送側の`SCHEDULED`を区別し、HTTPアダプターが翻訳する | 同じ「完了」が別の事実を指す誤解を防ぐ | 名前の置き換えだけでは境界が曖昧。モデル・データ・変更責任まで明らかにする |
| Package by Feature / Vertical Slice | 研修案内の編集、予約、注文確定など、利用者から見た変更単位にまとめる | 小さな要求を端から端まで追いやすい | 在庫の不変条件を各スライスに再実装すると乖離する。所有モジュールを通して使う |
| Package by Component / Component-Based Architecture | 在庫は`KitStock.hold/release`を公開し、在庫行やSQLを隠す。注文機能は`CheckoutOrders`を公開 | 実装を交換・修正する際の影響範囲が見える。公開する具象クラスでも成立 | 共通化だけを目的にInterfaceを量産すると変更経路が長くなる。公開面を小さく保つ |
| Service Layer / Application Service | CheckoutProcessが手順とローカルトランザクションを調整し、割引と注文遷移はOrderに置く | UI・HTTP・再開操作で手順を再利用できる | すべての分岐とSQLをサービスに集めると巨大化する。業務判断の帰属先を見直す |
| Orchestration | checkoutが在庫、注文、決済の成否を受けて次工程を選ぶ | 順序・補償・停止理由を一つの状態で説明できる | 調整役に各機能の詳細まで入ると結合が高まる。各サービスの公開操作だけを使う |
| Event-driven / Choreography | `CheckoutCompleted`に通知が、`OrderPaid`に集計が反応する | 発行側から下流の名前を外せる。事後処理を追加しやすい | イベントだけで長い処理をつなぐと、全体の進捗や補償責任を追いにくい。相関IDと所有者が必要 |
| Cross-feature Query / Read Model | 決済済み台帳と予約集計をreportingモジュールが持つ。Next.jsは表示用APIを読む | 更新用Serviceを順に呼ぶN+1を避け、表示向けの列・集約を選べる | 投影には遅延と再構築の負担。共有DB上の直接JOINを選ぶなら、許可するビュー・列の互換性を約束する |
| Saga / Process Manager | ローカルTXをつなぎ、確定した否決を在庫解放で補償する。checkout行が現在地を保持 | 外部I/O中にDBロックを持たず、再送・再起動に耐えられる | グローバルな即時ロールバックはできない。返金・取消は新しい業務操作。応答不明には照合が必要 |
| Workflow Architecture / Durable Execution | 教材ではDBのphaseと明示的なresumeで再開する。長いタイマーや多数の分岐を管理する製品例がTemporal | 長時間の業務状態をプロセスのメモリから切り離せる | 手作りの状態機械には再開運用が必要。エンジン導入時には履歴互換性・Activityの冪等性・基盤の運用が増える |
| Modular Monolith | 在庫・注文・配送などを1つのSpringアプリに含める。許可依存と内部参照をテストする | 同じDBのローカルTXを共有でき、運用単位も少ない | 共有DBの横断更新、独立スケール、障害分離が課題になる。別配備が必要な決済先はHTTP境界に置いた |

情報隠蔽を議論したParnasの原典は、工程順の分割と変更され得る設計判断を隠す分割の違いを示す。能力分割とユースケース駆動の双方が必要になる理由を、この視点から読める。[Parnas, 1972](https://doi.org/10.1145/361598.361623)・[Decompose by business capability](https://microservices.io/patterns/decomposition/decompose-by-business-capability.html)・[C4のComponent](https://c4model.com/abstractions/component)・[Service Layer](https://martinfowler.com/eaaCatalog/serviceLayer.html)・[Process Manager](https://www.enterpriseintegrationpatterns.com/patterns/messaging/ProcessManager.html)・[Saga](https://microservices.io/patterns/data/saga.html)

## 依存はどちらを向くか

| 呼ぶ側 | 公開される契約 | 呼ばれる側が所有するもの |
| --- | --- | --- |
| checkout | CheckoutOrders.prepare / collect / cancelUnpaid | ordersが注文状態・割引・取消可能性を持つ |
| checkout | KitStock.hold / release | inventoryが残数・引当行・ロック順を持つ |
| orders | PaymentGateway.charge | HTTPアダプターが外部形式とタイムアウトを翻訳。別プロセスの決済先が請求台帳を持つ |
| checkout | Shipping.schedule | shippingが発送予定の一意性を持つ |
| notification | CheckoutCompletedの事実 | notificationが確認メッセージの記録を持つ |
| reporting | BookingFeed / OrderPaid | reportingが読み取り側のデータを持つ |

呼び出し側が今すぐ答えを必要とする場合は、同じプロセスの公開Serviceを直接呼べる。Javaのpackage-privateは**同じパッケージ**だけからアクセスできる。子パッケージも別パッケージなので、`orders`から`orders.internal`のpackage-private型を直接参照する設計にはできない。ここでは子の実装が親の公開契約を実装する。Spring Modulithでは、ルートの公開型が原則として公開API、サブパッケージが内部となる。例外を公開するときはNamed Interfaceを検討する。[Java言語仕様 §6.6](https://docs.oracle.com/javase/specs/jls/se21/html/jls-6.html#jls-6.6)・[Spring Modulithのモジュール](https://docs.spring.io/spring-modulith/reference/fundamentals.html)・[構造検証](https://docs.spring.io/spring-modulith/reference/verification.html)

この実装のcheckoutが直接使えるSpringモジュールは`orders`、`inventory`、`shipping`。決済先は注文の支払いポートの先にあり、通知はcheckoutが発行した事実を購読する。Javaはビルド中に`ApplicationModules.verify()`を実行し、Pythonの静的importテストはreportingから`booking.public`への依存を許可する。[依存宣言](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/checkout/package-info.java)・[Javaの検証](https://github.com/hjosugi/architecture/blob/main/java/src/test/java/designs/ModuleTest.java)・[Pythonの検証](https://github.com/hjosugi/architecture/blob/main/python/api/tests/test_design.py)

## 「決済が返らない」を含めた合成

```mermaid
stateDiagram-v2
    [*] --> STARTED
    STARTED --> REJECTED_STOCK : 在庫不足・注文取消
    STARTED --> AWAITING_PAYMENT : 引当と進捗を保存
    AWAITING_PAYMENT --> AWAITING_PAYMENT : 応答不明・同じキーで照会相当の再送
    AWAITING_PAYMENT --> REJECTED_PAYMENT : 否決確定・引当解放
    AWAITING_PAYMENT --> COMPLETE : 承認確認・発送予定と通知意図を保存
```

| 失敗地点 | DBに残る事実 | 次の動作 |
| --- | --- | --- |
| 注文準備・在庫更新中 | 同じDBの未コミット変更はロールバック。checkoutの開始行は残る | 同じIDで再開する。在庫と注文の準備を同じローカルTXで再試行 |
| 決済先が請求を記録した直後に応答を喪失 | 在庫は引当済み、注文はPAYMENT_PENDING、checkoutはAWAITING_PAYMENT | 同じ注文ID・同じ金額で再送し、決済台帳の既存結果を受け取る。ここで在庫を解放すると、課金済みの注文を履行できなくなる |
| 決済が明示的に否決 | 注文はDECLINED | 在庫解放とREJECTED_PAYMENTへの遷移を同じTXにする。二度目のresumeでも在庫は増えない |
| 支払い成功後、発送予定の保存前に停止 | 注文はPAID、checkoutはAWAITING_PAYMENT | 再開時に支払済み状態から続行し、発送予定・COMPLETE・イベント記録を同時にコミット |
| 通知・集計の保存後に再配信 | 通知キーまたは適用済みイベントIDが残る | 同じキーへの再適用で二重計上を防ぐ。実メールへの拡張時にはプロバイダー側の冪等性も定める |

ここでの発送は自社DBへの予定登録であり、補償は未履行の在庫引当の解放である。配送業者が実際に出荷した後の取消には、返品・返金など別の業務フローが必要になる。現在の再開は同一PUTまたはresume APIで駆動する。期限切れ引当、自動再試行ジョブ、実決済の照合を追加する場合も、まず状態・キー・再開条件を決める。[オーケストレーター](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/checkout/CheckoutProcess.java)・[2プロセスの再起動テスト](https://github.com/hjosugi/architecture/blob/main/qa/checkout_recovery.py)

## 循環が見つかったとき

1. **注文→在庫→注文**の両方向が「次に何をするか」の判断なら、順序をcheckoutに移す。在庫は引当の可否を返し、注文の状態を操作しない。
2. 在庫から注文への依存が完了後の通知だけなら、事実をイベントで公開し、受信者が処理する。読み取り用途なら公開Queryまたは投影にする。
3. 両方が常に同じ条件を同じ瞬間に守り、同じ担当者が一緒に変更しているなら、集約・モジュールの統合も候補にする。共有関数を切り出す場合は、意味が両側で本当に一致するか確認する。
4. `shared`にOrder、Inventory、Paymentの全エンティティを移すと、依存グラフだけがきれいになり、変更は依然伝播する。共有する業務語には所有者・互換性・変更手順を持たせる。

同一DBなら同期合成＋一つのローカルTXが最も簡単な場合がある。異なるDBや外部事業者にまたがるときに、保持できるロック・見える事実・補償できる範囲を引き直す。[Sagaのアイソレーション上の注意](https://microservices.io/patterns/data/saga.html)
