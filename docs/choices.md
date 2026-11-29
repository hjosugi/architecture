# どのユースケースに、どの設計を使うか

例えば「注文を確定する」を起点にすると、設計上の問いは四つに分かれる。①どの変更を一緒に扱うか、②誰が業務ルールを守るか、③途中で失敗したらどこから再開するか、④どの単位を配備するか。Vertical Slice、DDD、Saga、Modular Monolithは、それぞれ異なる問いに答える。一つのAPIで併用できる。

## 提示された10ケースと実装

| ユースケース | この教材で選ぶ設計・コード | 利点 | 欠点・採用を見直す条件 |
| --- | --- | --- | --- |
| 単純なCRUD | VSA＋Transaction Script。[研修メモ](https://github.com/hjosugi/architecture/blob/main/python/api/catalog/notes.py) | 入力、SQL、応答を一か所で読める。入力境界の検証を残して重複マッピングを省ける | 同じ判定が複数操作に出たら修正漏れが生じる。その判定を切り出す |
| 一覧・検索API | VSA＋SpringのJdbcClient。[検索SQL](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/catalog/Notes.java) | 必要な列を直接取得する。バインド変数、安定したslug順、カーソルをSQLで表現できる | 検索仕様とSQL方言に依存。部分一致の全走査は索引・データ量に応じて再検討する |
| ダッシュボード | VSA＋Query Projection。[集計処理](https://github.com/hjosugi/architecture/blob/main/python/api/reporting/projection.py)・[集計画面](https://github.com/hjosugi/architecture/blob/main/typescript/app/dashboard/page.jsx) | 読みたい形に集計し、予約テーブルの構造から画面を独立させる | 未反映の期間がある。即時残席の判定には書き込み元を使う。再構築手順・重複排除も要る |
| 複雑な注文管理 | VSA＋戦術的DDD。[Order](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/orders/internal/Order.java) | 割引の端数、取消可能な状態、支払済みの再処理を一か所で検証できる | 状態が少ない初期は型が増える。配送・明細履歴の全件まで集約に入れると読み取りとロックが膨らむ |
| 決済処理 | VSA＋DDD＋Hexagonal。[注文の支払い](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/orders/internal/Orders.java) | 決済先の仕様と注文の状態遷移を独立させる。応答不明を再現できる | ポートを置いても二重課金は防げない。外部の冪等契約、照会または同一キーでの再送が要る |
| 外部API連携 | Ports and Adapters。[PaymentGateway](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/orders/internal/PaymentGateway.java)・[HTTPアダプター](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/orders/internal/HttpPayments.java) | タイムアウト、HTTP、外部の応答形式を端にまとめる。呼び出し元は業務結果を扱う | 形式変換と契約テストが増える。外部APIごとに失敗の意味と再試行可否を決める必要がある |
| モジュール間通知 | Application Event。[一時的な観測リスナー](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/reporting/PaidOrders.java) | 発行側は受信者を列挙しなくてよい。追加の観測を容易に差し込める | 通常の同期リスナーは呼び出し時間と例外を共有する。ログは元TXのコミットより先に出ることがある |
| 信頼性が必要なイベント | 同一アプリ内はEvent Publication Registry、予約集計はTransactional Outbox。[耐久リスナー](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/notification/Confirmations.java)・[Outbox](https://github.com/hjosugi/architecture/blob/main/python/api/booking/storage.py) | 業務変更と配信意図を同じコミットに含め、未処理を発見できる | 再処理の重複、未処理件数、保存期間、順序を設計する。送信先の外部副作用には別の冪等性が必要 |
| 大規模モノリス | Package by Feature＋VSA＋Spring Modulith。[依存宣言](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/checkout/package-info.java)・[構造検証](https://github.com/hjosugi/architecture/blob/main/java/src/test/java/designs/ModuleTest.java) | 単一配備・ローカル呼び出し・DBトランザクションを使いながら公開APIへの依存を検証できる | 同時リリースと障害範囲が残る。検証は生SQLで他機能のテーブルを読む違反まで自動検出しない |
| 独立したデプロイが必要 | Microservices。[別プロセスの決済台帳](https://github.com/hjosugi/architecture/blob/main/python/payment-provider/app.py) | 別DB、別プロセスで、決済だけの停止・更新・復旧を試せる | ネットワーク障害、互換性、タイムアウト、観測、運用担当が増える。教材では独立起動と障害を検証し、クラウドへの配備は対象外 |

SpringのJdbcClientはパラメーター束縛や結果取得を提供するAPIで、VSAは変更のまとめ方を決める。Event Publication Registryはトランザクショナルリスナーごとの処理状況を記録する。一般のOutboxは、業務DBのイベント行を中継する設計で、受信者の完了確認は別途決める。[JdbcClient](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/jdbc/core/simple/JdbcClient.html)・[Spring Modulith Events](https://docs.spring.io/spring-modulith/reference/events.html)・[Transactional Outbox](https://microservices.io/patterns/data/transactional-outbox.html)

## 同じ予約を4方式で読む

共通仕様は「1回の上限内で、残席を超えない数だけ予約する」。成功した受付番号の再送は、後続予約が入っても最初の残席を返す。入力の型、ロック、受付番号の記録、イベント記録は共通契約とし、業務判断の置き場所を比較できるようにした。

| 実行モード | 業務判断の場所 | 強み | 代価・変更時の違い |
| --- | --- | --- | --- |
| `script` | 操作単位の手続き。上限確認→条件付きUPDATE→受付保存。[Java](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/booking/internal/TransactionScript.java)・[Python](https://github.com/hjosugi/architecture/blob/main/python/api/booking/transaction_script.py) | SQLの更新件数で競合・残席不足を表現でき、処理順を追いやすい | 判定の一部はSQLに埋まり、検証に実DBが要る。別の入口でも同じ判定を複写するとずれる |
| `lite` | 業務名を使ったモジュールと小さな関数。具象ストアと関数を直接組み合わせる | 条件をDB抜きで試せる。集約、Factory、Repositoryの各階層を追加せずに済む | 引数・条件が増えると意味を取り違えやすい。文脈の文書化と命名はチームで続ける |
| `aggregate` | 小さなWorkshopSlotが自分の残席を更新する | 「状態＋操作」を同じ型に閉じ込める。禁止遷移が増える注文管理に発展させやすい | 集約の大きさ、並行更新、永続化を決める必要がある。今回の2条件だけだと記述量が増える |
| `functional` | GroupSizeを検証し、純粋なdecideがReservedまたはRefusedを返す | 拒否を値で表現でき、時刻・DB・HTTPなしで境界値を網羅できる。Javaのsealed型はswitchの分岐漏れをコンパイラが検出する | 型と失敗値を扱う変換が増える。関数を純粋に保っても並行更新はShellの責務として残る |

3種類のルールを同じファイルで見比べられる。4実装の共存は比較実験のためで、実製品では機能ごとに採用する1方式を残す。[Javaのルール](https://github.com/hjosugi/architecture/blob/main/java/src/main/java/designs/booking/internal/Rules.java)・[Pythonのルール](https://github.com/hjosugi/architecture/blob/main/python/api/booking/rules.py)

## 似ている設計手法の違い

| 手法 | 設計時の問い | 実装・メリット | デメリット・見分け方 |
| --- | --- | --- | --- |
| ユースケース駆動 | 誰が何を達成し、何が起きると失敗か | 「最後の1席に2人が申し込む」を受入テストへ直結 | 名詞のクラス図だけでは例外フローが消える。細かい画面操作まで仕様化すると変更が重い |
| Package by Feature / VSA | 何が一緒に変わるか | 研修案内と注文確定は別の変更単位。スライスの中にSQL、集約、外部ポートを選んで置ける | フィーチャー単位のフォルダーだけでは依存方向を保証できない。似たスライスで同じ不変条件を複製しがち |
| 戦略的DDD / DDD-Lite | 業務用語がどの文脈で何を意味するか | 「支払承認」「注文確定」「通知済み」を別の状態として会話できる。軽量なCRUDにも適用できる | 境界の合意と保守に人の時間がかかる。本稿のDDD-Liteは戦略的概念を残し戦術的要素を選ぶ便宜上の呼称 |
| 戦術的DDD | 同じコミットで守る不変条件は何か | Orderの割引・取消・状態遷移が一か所。集約には今回の整合性判断に必要な状態だけを読む | 関連する全データを集約に含めると過剰取得やロック競合。集約の不変条件とDB一意制約・排他は両方必要 |
| Clean Architecture | 内側の業務・ユースケースが何に依存するか | ReserveSeatsやPythonのhandlerは内側のBookingPortに依存。HTTPやDBを起動せずにユースケースをテストできる | 各円を必ず別DTO・別クラスにすると追跡コストが増える。入力形式や業務の意味が違う境界で変換する |
| Hexagonal / Ports and Adapters | 外部からどう駆動し、どの外部能力を使うか | HTTPとテストが同じユースケースを駆動し、決済ポートを外部HTTPが実装する | 薄いラッパーが増え得る。業務で観測できる契約を先に定義し、ベンダーの例外・型の漏出を防ぐ |
| Functional Core, Imperative Shell | 判断をどこまで純粋にできるか | decideに残席・上限・希望数を渡す。Shellがロック、永続化、応答変換を所有 | 判断に必要なデータ取得が大きいとI/O境界が太る。全履歴を関数に渡す設計は再検討する |
| Functional DDD | 業務語・許された状態・失敗を型と関数でどう表すか | GroupSize→配分→成功/拒否。HTTPコードは外で割り当てる | モデリングと型変換の負担。Pythonは型ヒントだけで実行時の妥当性を保証しないため境界でも検証する |
| 軽量なCQRS / Query Projection | 更新時と参照時のモデルを分ける価値があるか | 残席の即時判定と後追い集計を別の契約にできる。追加のDBサーバーやEvent Sourcingは不要 | 遅延・再構築・二重適用の設計が増える。単純な検索なら専用SQLだけで始められる |
| アーキテクチャの自動検証 | 境界が崩れたことをいつ知るか | Spring Modulith検証とPythonの静的importテストで、パッケージ構造を実行可能なルールにする | 動的import・リフレクション・SQL・データ所有は別の検査が必要。規約も仕様と一緒に更新する |

原典での重点は、Cleanがソース依存の方向、Hexagonalがアプリケーションと周囲の会話、Functional Coreが判断と副作用の配置にある。CleanとHexagonalは重なり、Functional DDDは業務の型・状態の表現を加える。[Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)・[Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture)・[Functional Core, Imperative Shell](https://www.destroyallsoftware.com/screencasts/catalog/functional-core-imperative-shell)・[Domain Modeling Made Functional](https://pragprog.com/titles/swdddf/domain-modeling-made-functional/)

ユースケース記述はアクターの目的、基本フロー、代替フローを合意する方法。VSAはその変更をコードに並べる方法。Transaction Scriptは1操作の手続き化。これらは同じスライスに収まる。[Use-Case Foundation](https://www.ivarjacobson.com/publications/use-case-foundation)・[Vertical Slice Architecture](https://www.jimmybogard.com/vertical-slice-architecture/)・[Transaction Script](https://martinfowler.com/eaaCatalog/transactionScript.html)

## 重すぎるDDDを既存コードから軽くする

| 兆候 | 次の変更で試すこと | 残す判断基準 |
| --- | --- | --- |
| HTTP DTO→サービスDTO→Repository DTOが同じ4フィールド | 案内メモ1件を縦に選び、公開HTTP契約と既存テストを固定し、同じ意味の中間型を外す | 外部公開フィールド制限、単位変換、権限境界の型は意味がある。DBエンティティをHTTPで丸ごと公開すると契約が広がる |
| RepositoryがORMメソッドを転送するだけ | 一覧ではJdbcClient/SQLをスライスに直置きする | 決済やロック付き予約のように、呼び出す意味・副作用・失敗契約がある境界は残す |
| 集約ロードにJOINや子の全件取得が増える | 「この操作で同時に守る条件」を一文で書き、必要な行だけをロックする。商品説明や通知履歴は参照へ回す | 複数行にまたがる制約が実在するなら、同一TX・制約・再試行を先に設計する |
| すべての書き込みがイベントを発行する | 受信者、処理を失った場合の影響、再送責任を特定する。単純編集は直接保存する | 送信が必須なら業務データと配信意図を同時に永続化する |
| 「何割にDDDを使うか」で止まる | 変更履歴、障害例、待ち時間、同じ規則の重複箇所を数えて機能単位で決める | 掲載研究から「コアは10〜20%」という一律の割合は導けない。各境界で得られる利益と負担を記録する |

巨大集約の縮小では、集約をまたぐ即時整合性の要求自体も業務担当者に確認する。単純なCRUDにも言葉の統一やデータの所有者を決める価値がある。[Effective Aggregate Design](https://www.dddcommunity.org/library/vernon_2011/)・[Bounded Context](https://martinfowler.com/bliki/BoundedContext.html)
