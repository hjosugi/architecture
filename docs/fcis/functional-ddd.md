# Functional DDD

Functional DDD（関数型ドメイン駆動設計 / 関数型ドメインモデリング）は、DDD の戦略的・戦術的な考え方に、関数型プログラミングの型と不変性を組み合わせる。代表的な原典は Scott Wlaschin の *Domain Modeling Made Functional*（2018）。F# で書かれているが、考え方は Rust、Kotlin、Java、TypeScript に移植できる。

中心の問いは「どのクラスにどのメソッドを置くか」ではなく、**「業務のどんな状態と失敗を、型で表せるか」**である。

## 核となる考え方

| 原則 | 内容 |
| --- | --- |
| 型でドメインを表す | 直積型（AND）と直和型（OR）で状態・制約・選択肢を表す |
| 不変性 | 状態を書き換えず、新しい値を作る |
| ワークフローをパイプラインにする | 入力 → 検証 → 判断 → 出力を関数の連鎖にする |
| 明示的なエラー | 例外ではなく `Result` / `Either` / `Option` で返す |
| 不正な状態を表現不能にする | フラグの組み合わせではなく、別の型にする |
| 境界に I/O を寄せる | DB・HTTP・時計は端で扱う（FCIS） |

## Transformation-Oriented Programming

Wlaschin の本質は「状態を変えるな、新しい値を作れ」。注文は `UnvalidatedOrder` から `ValidatedOrder`、`PricedOrder` へと**別の型に変換**されていく。元の値は変更しない。

```
UnvalidatedOrder → validate → ValidatedOrder → price → PricedOrder
```

各段階が別の型なので、検証前の注文を価格計算に渡す誤りはコンパイルエラーになる。Rust では所有権の移動によって、変換後の古い値を再利用することも防げる。

```rust
pub struct UnvalidatedOrder { pub id: String, pub address: String }
pub struct ValidatedOrder { pub id: OrderId, pub address: Address }

pub fn validate(order: UnvalidatedOrder) -> Result<ValidatedOrder, ValidationError> {
    let id = OrderId::new(order.id)?;
    let address = Address::new(order.address)?;
    Ok(ValidatedOrder { id, address })
}
```

## 型の組み立て方

- **AND（直積）**: `struct Order { id, customer, lines }`。全部必要。
- **OR（直和）**: `enum Payment { Cash, Card(CardInfo), Check(CheckNo) }`。どれか 1 つ。
- **newtype**: `struct OrderId(u64)`。同じ `u64` でも `CustomerId` と取り違えない。
- **Smart Constructor**: `UnitQuantity::new` で範囲を検証し、不正な値を作れなくする。
- **NonEmptyList**: 空を許さない構造で「注文に 1 行以上」を表す。

```java
record Quantity(int value) {
    Quantity {
        if (value <= 0) throw new IllegalArgumentException();
    }
}
```

## エラーを型で表す

```rust
pub enum PlaceOrderError {
    Validation(ValidationError),
    OutOfStock(ProductCode),
    PaymentUnconfirmed,
}
```

「業務上の拒否」「インフラの失敗」「プログラムの不具合」を分ける。業務上の拒否は値として返し、インフラの失敗は再試行可能性を持つ型にする。

## OOP の DDD との違い

| 観点 | OOP の DDD | Functional DDD |
| --- | --- | --- |
| 状態 | オブジェクトが持つ | 値として渡す・返す |
| 状態遷移 | メソッドが書き換える | 新しい型の値を作る |
| 不変条件 | コンストラクタとメソッドで守る | 型と Smart Constructor で守る |
| 分岐 | ポリモーフィズム | パターンマッチ + 網羅性検査 |
| エラー | 例外 | Result / ADT |
| 副作用 | ドメインに混ざりやすい | Core の外に出す |
| 拡張 | サブタイプ追加が容易 | 操作追加が容易（Expression Problem） |

どちらが優れているという話ではない。**データの形が変わる変更が多いなら型と関数、振る舞いの種類が増えるなら OOP のポリモーフィズム**が向く。Java の `sealed` + `record` + `switch` は、両方の中間を作れる。

## 実プロジェクトの例

### Kotlin: allousas/functional-domain-driven-design

DDD、FP、Hexagonal、マイクロサービスを Kotlin で組み合わせた実践例。個人融資「Give me the loan!」を題材に、Event Storming でサブドメインを発見し、Bounded Context（Acquisition、Scoring、Loan application、Loan evaluation、Negotiation & Billing）に分ける。評価コンテキストでは、業務ワークフローを純粋関数のパイプラインとして書き、エラーをモナド（`Either`）で扱い、Hexagonal のポートで外部とつなぐ。Anemic Domain Model を FP でどう避けるかも扱っている。

- リポジトリ: [allousas/functional-domain-driven-design](https://github.com/allousas/functional-domain-driven-design)
- 特徴: 「Bounded Context は DDD のモナド」という比喩、業務ワークフローをパイプラインにする、Kotlin の型で失敗を表す。

### Rust: Domain Modeling Made Functional の実践

Wlaschin の本を Rust で読み直すと、F# のレコードは `struct`、判別共用体は `enum`、パイプラインはメソッドチェーンや関数呼び出しに対応する。Rust の所有権は、状態遷移で古い値を使えないことを型で示せる点が F# と違う。`newtype`、`NonEmptyList`、Smart Constructor、DTO による境界防御、Repository を trait で抽象化する方法が実装できる。

- 読書メモ: [Rust でも学べる関数型ドメイン駆動設計](https://syu-m-5151.hatenablog.com/entry/2026/01/22/000000)
- 本教材の Rust 実装: [rust/](../languages/rust.md)（`cargo test` で純粋コアを検証）

## 注意点

- **ORM との相性**: 変更追跡を前提とする ORM と、不変のドメイン型はぶつかりやすい。永続化用の型（DTO / Row）とドメイン型を分ける。
- **型が増えすぎる**: すべてを newtype にすると変換だらけになる。取り違えると困る境界だけ型を分ける。
- **学習コスト**: チームが `Result`、`Option`、パターンマッチに慣れていないと、レビューの負荷が上がる。小さなスライスから導入する。
- **並行性は別問題**: 型で不変条件を守っても、DB の同時更新は防げない。ロック・一意制約・再試行は Shell で設計する。

## この教材での対応

| 題材 | Functional DDD の要素 | 実装 |
| --- | --- | --- |
| 注文取消 | ADT の判断、時刻を引数に | [functional.md](../functional.md) |
| 座席予約 | `GroupSize`、`Reserved / Refused` | [Rust](https://github.com/hjosugi/architecture/blob/main/rust/src/booking.rs)・[Go](https://github.com/hjosugi/architecture/blob/main/go/core/booking.go) |
| 注文状態 | 状態ごとの遷移関数 | [Rust](https://github.com/hjosugi/architecture/blob/main/rust/src/order.rs)・[Go](https://github.com/hjosugi/architecture/blob/main/go/core/order.go) |
