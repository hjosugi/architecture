# Mockが増えたときの設計と、次に試す手法

注文取消のテストで「メールの送り先」「決済APIの返答」「現在時刻」「在庫」を毎回設定しているのに、知りたいのは返金額だけ、という場面を考える。まず注文時刻・評価時刻・注文額・発送状態で答えを出せる関数を抜き出す。DBを挟む順序や再送が残るなら、その取消だけをUseCaseとして独立させる。入力が同じでも外の状態で答えが変わる権限・残席・為替などは、読み取る時点と整合性も決める必要がある。[Google Testing Blog、2025年10月20日](https://testing.googleblog.com/2025/10/simplify-your-code-functional-core.html?hl=fr_CA)・[Gary BernhardtのFCIS](https://www.destroyallsoftware.com/screencasts/catalog/functional-core-imperative-shell)・[Jimmy BogardのVertical Slice Architecture](https://www.jimmybogard.com/vertical-slice-architecture/)

## どこまで分けると、何が楽になるか

| 観察した問題 | 最初に変える箇所 | 別に必要な確認 |
| --- | --- | --- |
| 説明文のCRUDに、内容が同じDTOとServiceが何段もある | HTTP境界で検証した値を小さなSQL処理へ渡す | 文字数、欠損、DB制約、HTTP形式 |
| 金額ルールを一つ追加するだけでMockを五つ準備する | 値と時刻を受け取るPolicyを抽出する。単純な呼び出し元なら既存Serviceのままでよい | 読み取った値が更新まで有効か。ロック、バージョン条件、ロールバック |
| 取消だけが台帳を更新し、再送時に元の金額を返す | この機能だけ `CancelTicketOrder` / `cancel_order` を置く | 同一注文への競合、エラー、応答を失った後の再送 |
| 注文確定が在庫・決済・配送を横断する | checkoutが手順と進捗を所有し、各モジュールの公開APIを呼ぶ | 決済不明時の引当保持、確定否決時の補償、通知の重複排除 |
| 送信先が外部サービスで障害を再現しにくい | 課金という業務操作に狭いPortを置く | 契約とタイムアウトを別プロセスのアダプターで試験する |

UseCaseは利用者の目的を表す名前。Serviceは公開窓口や技術的な調整に使える。各操作へ機械的に両方を置くと修正ファイルだけが増える。Javaのインターフェースは `PaymentGateway`、実装は `HttpPayments` のように契約と技術の差を名前に出せる。Pythonは関数やProtocol、TypeScriptは型や関数のシグネチャで同じ境界を表せる。

`common`、`util`、`config`に移す判断にも業務上の所有者が使える。返金丸めは取消、発送予定の組み立ては配送に置く。DB接続・アプリの組み立ては起動時の構成に置く。同じ式が二つあっても将来別の理由で変更されるなら分ける。両文脈が互換性を共同管理する小さな型だけをShared Kernelの候補にする。

## 1,001円の注文で何を保証するか

| 与えられた状態 | 初回の応答 | 再送・失敗時の扱い |
| --- | --- | --- |
| 未発送、注文後24時間未満 | 1,001円のクレジット | 翌日の再送でも保存した1,001円 |
| 未発送、ちょうど24時間以降 | 80%を円未満切り捨てで800円 | 同じ注文IDの同時再送も同じ台帳行を参照 |
| 発送済み | HTTP 409 / `already_shipped` | 台帳への追記は0件 |
| 存在しない注文 | HTTP 404 / `unknown_order` | IDが存在しない限り同じ結果 |
| 記帳した後、注文更新前にDB例外 | 未コミット変更をロールバック | 再送で計1件。Pythonの障害注入で残高側も検査 |

返金額はすべてJPYの整数。24時間は注文時刻からの経過時間で、営業日の区切りは使わない。ここでの返金は自社ストアクレジット。同じDBで確定できる。カード会社の処理を組み込む場合、先方の記帳後に応答が失われるので、返金依頼額と安定した返金キーを先に保存し、同じ依頼を照会・再送する必要がある。受領確認前に返金済みを表示するのは誤りになる。[Java](languages/java.md)・[Python](languages/python.md)・[Next.js](languages/typescript.md)・[決済APIの冪等性の例](https://docs.stripe.com/api/idempotent_requests)

## 関数型の道具をどう読むか

| 道具 | この教材での読み方 | 利点と負担 |
| --- | --- | --- |
| 不変データ・純粋関数・関数合成 | 決定に必要な値を引数にする。値引き→税計算のように順序に意味があれば、短い関数を並べて仕様にする | 入出力だけで検査できる。金額の型・順序・丸め単位を先に決める |
| ADT・Result・Railway Oriented Programming | `Approve / Reject / AlreadyCancelled`を値にする。最初の拒否で終了する入力処理にResultの合成が向く | 想定した拒否を明示できる。I/O障害まで業務上の拒否にまとめると再試行可否を失う。[ROP](https://fsharpforfunandprofit.com/rop/) |
| 高階関数・Dependency Rejection | 規則ごとにPortを作る前に、読み取った時刻や状態を渡せるかを見る。4種類の予約戦略は関数の引数として選べる | 差し替えが狭く済む。ロックの外で古い状態を読めば判断の正しさは保証できない。[原典](https://blog.ploeh.dk/2017/02/02/dependency-rejection/) |
| Decider・Reducer | `decide(state, command)`で許可・拒否またはイベントを決める。イベント駆動にする場合は `evolve(state, event)`で次の値を返す | 変更可能な状態を限定できる。イベント履歴から復元するには順序とスキーマ互換性が別途必要。本教材の取消は判断＋現在状態を保存する |
| 宣言的な処理 | 一覧検索・集計はSQLで条件と投影を表す | DBが実行計画を選べる。索引や読み出し件数は実測する |

## 既存手法と2025〜2026年の進展

下表は適用条件の違いを比べるためのもの。年月のある資料は公表年を示し、古くからある考え方は原典または現行仕様に結び付けた。「実装」は教材で動く範囲、「応用」は取り入れるときに増える責務を示す。

| 手法 | どこで効くか | メリット | デメリット・教材との関係 |
| --- | --- | --- | --- |
| Data-Oriented Programming | Javaで状態と判断結果をrecord・sealed型にする | 新しい状態に未対応のswitchを見つけやすい | 可変要素は別途扱う。CPUキャッシュ向けのメモリ配置とは目的が違う。実装はJDK 21。2026年のcarrier構想は言語設計案として扱う。[Inside Java](https://inside.java/2026/01/27/beyond-records/) |
| Parse, Don’t Validate | 未知の入力を入口で一度解釈 | 後段は検証を通過した値を扱える | 時間で変わる在庫・権限は再確認が要る。実装例はNext.jsのレシート解析。[原典](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/) |
| Dependency Rejection | 現在時刻をPolicyの引数にする | ClockのMockを使わず24時間ちょうどを試せる | DB競合の解決はShellに残る。両バックエンドで実装。[原典](https://blog.ploeh.dk/2017/02/02/dependency-rejection/) |
| Locality of Behavior | ある変更で読み書きするコードを近くに置く | 取消のUI・Action・結果型を一緒に読める | 他機能と共通の不変条件を複製しやすい。実装はNext.js取消スライス。[htmx](https://htmx.org/essays/locality-of-behaviour/) |
| Architecture Fitness Functions | 禁止した依存が増えたらビルドを落とす | 境界が継続検証できる | 型依存だけでは生SQLの越境を見逃す。JavaのModulithとPythonのimport検査を実行。[公式ガイド](https://docs.spring.io/spring-modulith/reference/verification.html) |
| Functional Domain Modeling / FDDD | 許可された入力・結果・業務手順を型と関数にする | 拒否可能な工程が表に出る | 小さなCRUDでは型間変換が増える。取消の結果型と予約の入力型が実装例。[Wlaschin、2018](https://pragprog.com/titles/swdddf/domain-modeling-made-functional/) |
| Sans-I/O | プロトコルが受けたバイト列から応答やイベントを求める | socket・時刻と切り離して分割到着等をテストできる | バッファや揮発状態をShellで管理する。HTTPをフレームワークに任せるこのAPIでは応用候補。[Sans-I/O](https://sans-io.readthedocs.io/) |
| Dataflow | 大量のイベントを変換・集計するパイプライン | 窓・集計・実行順の意図を表せる | 遅延到着、再送、順序の定義が必要。既存の予約投影が小さな題材。Beamは大きくなったときの候補。[Apache Beam](https://beam.apache.org/documentation/programming-guide/) |
| Effect System | 成功値・失敗型・実行に必要な環境を型で追う | 非同期処理を合成するときに依存と失敗が見える | 実行系とチームの習熟が必要。今回のNext.jsは取消のunionで十分。Effectは比較対象。[Effect](https://effect.website/docs/getting-started/the-effect-type/) |
| Durable Execution | 外部処理にまたがるフローの途中から再開する | 再起動時に未完了の操作を特定できる | 個々の課金やメールには重複排除が要る。教材では明示的な進捗表を実装。Netflixはクラウド運用にTemporalを採用。[Netflix](https://netflixtechblog.com/how-temporal-powers-reliable-cloud-operations-at-netflix-73c69ccb5953)・[CIDR 2026](https://www.vldb.org/cidrdb/2026/consistency-and-correctness-in-data-oriented-workflow-systems.html) |
| Deterministic Simulation Testing | 時刻・通信・スケジューリングを制御し、障害の発生順を再現する | 同じ失敗を同じ履歴でデバッグできる | シミュレーターと実機の差を評価する。教材はSQLiteの操作列と実プロセスへの障害注入を実行。FoundationDBはシステム全体のシミュレーションの事例。[FoundationDB論文](https://www.foundationdb.org/files/fdb-paper.pdf) |
| Statecharts | 支払い・発送など複数の状態や階層を持つ長いフロー | 許されるイベントと到達状態を図で点検できる | 状態の積と永続化の互換性が課題。checkoutは単純な状態機械で、階層・並行領域が必要ならStatechartsが候補。[W3C SCXML](https://www.w3.org/TR/scxml/) |
| Specification by Example | 仕様合意を業務で使う金額・状態・期待結果で表す | QA・開発・業務担当が同じ反例を読める | 例が期待値の丸写しになると漏れが残る。共通HTTPシナリオを両言語に実行。[Gherkin](https://cucumber.io/docs/gherkin/reference/) |
| Spec-Driven Development | 仕様・受入条件を先に版管理して実装につなぐ | 大きい変更で目的と影響を追える | 仕様を更新するコストがある。小さな変更は受入例1件で足りる。GitHub Spec Kitはツールの一例。[公式リポジトリ](https://github.com/github/spec-kit) |

## 追加で試すならモデルベースのAPIテスト

「同じ注文への返金は最大1回」「完了した要求の再送は当初の金額を返す」を参照モデルにする。ICST 2026のIcePickはTLA+・TLCでモデルの到達状態を探索し、Glacierの実行可能な契約でAPIの応答を検査した。評価はEvoMasterベンチマーク上であり、モデルの範囲・状態数が実務のコストを左右する。この教材ではPython標準ライブラリで54個の短い操作履歴を全列挙し、実SQLiteとの不一致を検出する。正式なモデル検査と比べる出発点になる。[ICSTの発表](https://conf.researchr.org/details/icst-2026/icst-2026-research/43/Systematic-API-Testing-Through-Model-Checking-and-Executable-Contracts)・[実行できるテスト](https://github.com/hjosugi/architecture/blob/main/python/api/tests/test_cancellation_sequences.py)
