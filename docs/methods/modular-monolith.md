# Modular Monolith と Virtual Threads

マイクロサービスは分割の答えではなく、分割の一手段である。Gartner は 2018 年にマイクロサービスが幻滅期に入ったとし、分散システムの複雑さ（データ所有、Saga、運用、専門家の必要性）を理由に挙げた。Amazon Prime Video はマイクロサービスからモノリスへ戻してコストを削減し、Martin Fowler は *Monolith First* を提唱している。

その中間が **Modular Monolith** である。1 つのデプロイ単位のまま、内部を業務境界で分け、境界をコードとテストで守る。

## Modular Monolith の 3 条件

Kamil Grzybek の定義では、各モジュールは次を満たす。

1. **独立していて交換可能** — 疎結合・高凝集。呼び出しが多く頻繁な 2 モジュールは、分けるのではなく統合を考える。
2. **必要なものを全て備える** — 技術層（Controller / Service / Repository）ではなく、業務機能の垂直なまとまりとして完結する。
3. **明確な契約を持つ** — 外部に公開するのは API・イベントなどの契約だけ。内部はカプセル化する。

DDD が論理的な境界の地図なら、Modular Monolith はその境界をコードで強制する手段である。マイクロサービスも同じ境界を強制するが、運用の複雑さを伴う。

### Grzybek の定義を正確に読む

- **Monolith** は「デプロイ単位が 1 つ」という意味だけ。モジュール性や品質を何も語らない。
- **Modular Monolith** は、モノリスを明示的にモジュール分割したもの。
- モジュールの独立性は 3 つで測る。①依存の数、②依存の強さ（呼ぶメソッドの多さ・頻度）、③依存先の変更頻度。
- モジュールは技術層ではなく**業務機能**で切る（Vertical Slice）。技術的な変更より業務の変更の方が多いから。
- 契約は同期の Facade でも非同期のイベントでもよい。公開するものだけが API で、それ以外はカプセル化する。

依存的に強く結び付いた 2 モジュールは、無理に分けず統合する方がよい。

## パッケージ構成の例

Zenn のサンプル（Spring Boot + Spring Modulith）は、Bounded Context ごとに `domain` / `application` / `infrastructure` / `adapter` を持たせる。

```
com.example
├── api/rest              # HTTP の入口（Controller）
├── config                # Virtual Thread などの設定
├── order                 # Order コンテキスト
│   ├── domain            # Order（confirm / cancel / isPending）
│   ├── application       # OrderService、DTO、Command
│   ├── infrastructure    # OrderRepository
│   └── adapter           # OrderCreatedEvent など
├── inventory             # Inventory コンテキスト
├── shipping              # Shipping コンテキスト
└── notification          # Notification コンテキスト
```

この教材の [Java 実装](../languages/java.md) も近い形をとる。`designs.orders`、`designs.inventory`、`designs.checkout` などがモジュールで、`internal` に実装を置く。Spring Modulith の `ApplicationModules.verify()` をビルドで実行し、公開型以外への依存と循環を検出する（[ModuleTest.java](https://github.com/hjosugi/architecture/blob/main/java/src/test/java/designs/ModuleTest.java)）。

## Spring Modulith が提供するもの

- 公開パッケージ以外への参照禁止（既定）
- 循環依存の検出
- モジュール単位の Integration Test
- モジュール構成のドキュメント生成
- イベントの発行と購読（Event Publication Registry）
- モジュール単位の観測

境界は「説明する」だけでなく「壊れたらテストが落ちる」ようにする。これが Architecture Fitness Function になる。

## Virtual Threads が変えるもの

Java 21 の Virtual Threads は JVM が管理する軽量スレッドで、I/O 待ちの間に OS スレッドを占有しない。

| 項目 | Platform Thread | Virtual Thread |
| --- | --- | --- |
| 管理 | OS | JVM |
| マッピング | OS スレッドと 1:1 | 少数の OS スレッドに N:1 |
| I/O ブロッキング | スレッド全体が停止 | スレッドを解放して別の処理へ |
| メモリ | 約 1MB / スレッド | 数KB〜 |
| 最大数 | 数千 | 数百万単位 |

高スループットで待機の多いアプリケーションに向く。モノリスでスレッドが枯渇するからという理由だけでサービスを分割する必要が減り、リアクティブコードでドメインモデルを汚さずに済む。Spring Modulith のイベント処理も、スレッドプールの心配をせずに並列化しやすい。

## ベンチマークを読むときの注意

Zenn のサンプルは、Virtual Threads の I/O シミュレーションで約 91 倍、DB 書き込みを含む注文処理で約 4 倍の改善を報告している。ただし、これは **sleep 中心の合成負荷**と H2 のローカル実行であり、一般的な業務 API の改善率ではない。DB がボトルネックなら、Virtual Threads だけでは解決しない。

見るべき点は「待機の割合」「DB の接続数と競合」「ピン留め（synchronized や native 呼び出し）」「外部 API のタイムアウト」である。

## この教材との関係

| 論点 | このリポジトリでの扱い |
| --- | --- |
| モジュール境界 | Spring Modulith の検証、Python の import 検査 |
| 業務ごとの分割 | `orders`、`inventory`、`shipping`、`notification`、`checkout` |
| データ所有 | 共有 DB のまま。SQL の越境は別途レビューが必要 |
| 分散との比較 | 決済だけ別プロセスに切り出し、応答喪失と再起動を検証 |
| 並行性 | 残席の条件付き UPDATE、SQLite の `BEGIN IMMEDIATE`、`FOR UPDATE` |

Modular Monolith は「マイクロサービスにしない」ことではなく、**境界を保ったまま分散の判断を先送りする**設計である。分散が必要になったとき、境界が既にテストされていれば切り出しやすい。

## 参考

- [Zenn: DDDのその先へ。Spring Boot × Virtual Threadsで描く、高並列時代のドメインモデル](https://zenn.dev/)（2026年1月19日）
- [Spring Modulith](https://docs.spring.io/spring-modulith/reference/)
- [Kamil Grzybek: Modular Monolith](https://www.kamilgrzybek.com/blog/posts/modular-monolith-primer)
- [Martin Fowler: MonolithFirst](https://martinfowler.com/bliki/MonolithFirst.html)
- [JEP 444: Virtual Threads](https://openjdk.org/jeps/444)
