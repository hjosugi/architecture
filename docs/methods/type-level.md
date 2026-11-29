# 型レベルのDDD（OOPのための関数型DDD）

Yuito Sato（ログラス）の *ビジネスロジックを「型」で表現するOOPのための関数型DDD*（Object-Oriented Conference 2024）は、**Haskell など関数型言語へ移行せず**、Kotlin / TypeScript / Java のような OOP 言語に関数型のエッセンスだけを足して DDD を型安全にする方法を紹介している。

- 発表: [Speaker Deck](https://speakerdeck.com/yuitosato/functional-and-type-safe-ddd-for-oop)
- セッション: [Object-Oriented Conference 2024](https://fortee.jp/oocon-2024/proposal/b31c9818-3cb8-4350-adfe-cbc839cdf829)
- 原典: Scott Wlaschin, *Domain Modeling Made Functional*

## なぜ型で表すのか

実装ミスを見つける順番は「コンパイル → 自動テスト → 手動テスト」。テストは全ケースを網羅できず、テストコード自体も保守対象になる。**型で表現できた範囲はコンパイルで守れる**。型で表せる範囲を広げるほど、早い段階でミスを弾ける。

典型的な失敗例:

```kotlin
class Task(
    val title: String,
    val status: TaskStatus,
    val completedAt: LocalDateTime?, // 進行中でも入ってしまう
)
```

`InProgress` なのに `completedAt` を持つ状態を作れてしまう。コンストラクタでガードすると実行時まで分からず、ガード自体にもバグが入り得る（資料では実際に `&&` と `||` の誤りが紹介されている）。

## 3つのテクニック

### 1. モデルの状態を代数的データ型で表す

状態ごとに必須項目が違うなら、状態ごとに**別の型**にする。共通部分は `sealed interface` でまとめ、各状態を直和のメンバーにする。

```kotlin
sealed interface Order {
    val orderId: OrderId
    val customerId: CustomerId
    val shippingAddress: Address
    val lines: NonEmptyList<OrderLine>

    class UnconfirmedOrder(...) : Order
    class ConfirmedOrder(..., val confirmedAt: LocalDateTime) : Order
    class CancelledOrder(..., val cancelledAt: LocalDateTime, val cancelReason: String?) : Order
    class ShippingOrder(..., val shippingStartedAt: LocalDateTime, val shippedBy: ShipperId) : Order
}
```

- 直積（AND）: `CancelledOrder = OrderId × … × LocalDateTime × String`
- 直和（OR）: `Order = Unconfirmed ⊕ Confirmed ⊕ Cancelled ⊕ Shipping`

これで「発送済みなのにキャンセル理由を持つ」状態は**コンパイルできない**。`when` に `else` を書かなくても、分岐が足りなければコンパイルエラーになる。

TypeScript なら `type Order = Unconfirmed | Confirmed | Cancelled | Shipping`。継承との違いは「集合を閉じられるか」、enum との違いは「各ケースが構造を持てるか」。

### 2. 状態遷移を型と全域関数で表す

`Order` に `cancel()` を置くと、全状態の分岐が必要になり、テストも 4 ケース要る。代わりに**その遷移が可能な型にだけメソッドを置く**。

```kotlin
class ConfirmedOrder(...) : Order {
    fun cancel(cancelReason: String?, now: LocalDateTime): CancelledOrder =
        CancelledOrder(..., cancelledAt = now, cancelReason = cancelReason)
}

class ShippingOrder(...) : Order // cancel を持たない
```

呼び出し側は `when (order)` で状態ごとに扱う。`ShippingOrder` に対して `cancel` を呼べばコンパイルエラーになる。

ここで大事なのは**ルールとハンドリングを分ける**こと。

- ルール: 「確定済みのみキャンセルできる」を型で表す
- ハンドリング: 未確定・キャンセル済み・発送済みのときに利用者へ何を返すか

ルールの適用は型で守り、ハンドリングは `when` とテストで守る。型で守れる範囲を最大化する。

## 全域関数（Total Function）

すべての入力に対応する出力がある関数を全域関数と呼ぶ。`12 / x` は `x = 0` で失敗するので全域ではない。入力を `NonZeroInt` に絞れば全域になる。

```kotlin
class NonZeroInt(val value: Int) {
    init { require(value != 0) { "NonZeroInt must not be zero" } }
}

fun divide12By(denominator: NonZeroInt): Int = 12 / denominator.value
```

これは「正常な値を返せる範囲まで入力を型で絞る」という考え方で、[Parse, Don't Validate](../fcis/toolbox.md) と同じである。`OrderId`、`NonEmptyList`、`EmailAddress` も同じ役割を持つ。

### 3. ロジック内のDBアクセスを高階関数で表す

理想は「①最初に全部読む → ②純粋に処理する → ③最後に書く」。しかし現実には、ドメインロジックの途中で外部データが欲しいことがある。

`ProductRepository` を丸ごと DI すると、依存が大きくテストしづらい。代わりに**必要な関数だけ**を渡す。

```kotlin
class UnconfirmedOrder(...) {
    companion object {
        fun create(
            customerId: CustomerId,
            shippingAddress: CreateAddressParam,
            lines: List<CreateOrderLineParam>,
            getProduct: (ProductId) -> Product?,
        ): UnconfirmedOrder { ... }
    }
}
```

呼び出し側は、先に商品をまとめて読み、その中から引く。これで N+1 を避けつつ、ドメインのインターフェースは崩れない。

```kotlin
val targetProducts = productRepository.listByIds(targetProductIds)
val order = UnconfirmedOrder.create(
    ..., { productId -> targetProducts.find { it.id == productId } },
)
```

**悪用禁止**: 注入してよいのは「外部システム・DB の責務をドメイン層から隠す」ための関数だけ。価格計算のようなドメインの責務を関数で注入してはいけない。非同期の関数を渡す場合も、先読みできるならキャッシュして同期にする。

## この教材への対応

| テクニック | このリポジトリ |
| --- | --- |
| 状態ごとの別型 | Java の `sealed interface Payment`、Rust の `enum Decision` |
| 遷移可能な型にだけメソッド | Rust `OrderRecord::cancel`、Go `OrderRecord.Cancel` |
| 全域関数 | `GroupSize::new`、`NonZeroInt` 相当 |
| 高階関数で依存を注入 | `Decision` を渡す予約、`getProduct` 相当 |
| 網羅性 | Java / Rust はコンパイラ、Go はテストで補う |

## 発表で扱わなかったこと

- `Result` / `Either` による異常値の表現（標準サポートが少なく、言語選定から見直す必要があるため）
- 非同期の依存を関数で渡す場合の設計
- ADT の RDB 永続化（ENUM・別テーブル・nullable カラムで表現し、変換はインフラ層）
- ワークフローなど関数型DDD固有のアーキテクチャ

## 参考

- [Speaker Deck](https://speakerdeck.com/yuitosato/functional-and-type-safe-ddd-for-oop)
- [Domain Modeling Made Functional](https://pragprog.com/titles/swdddf/domain-modeling-made-functional/)
- [Functional DDD](../fcis/functional-ddd.md)
- [関数型の道具](../fcis/toolbox.md)
