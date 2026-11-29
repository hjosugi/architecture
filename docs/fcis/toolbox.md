# 関数型の道具

FCIS を支える関数型の道具は、Java の `record` / `sealed` / パターンマッチ、Python の `dataclass` / `Union`、Rust の `struct` / `enum` / `match`、Go の struct と型付き定数で実装できる。すべてを関数型言語で書く必要はない。

## 一覧

| 道具 | 用途 | この教材での例 |
| --- | --- | --- |
| 純粋関数 | 副作用のない判断 | `decide(order, now)` |
| 不変性 | 意図しない変更の防止 | `record`、`frozen dataclass`、Rust の値渡し |
| 関数合成 | 小さな関数の組み合わせ | 小計 → 割引 → 税 |
| 代数的データ型（ADT） | 成功・失敗・状態の表現 | `Approve / Reject / AlreadyCancelled` |
| Result / Railway Oriented Programming | 失敗を含む処理の連鎖 | `Result<T, E>`、`?`、`match` |
| 高階関数 | 規則を引数にする | `Decision` を渡す |
| Dependency Rejection | 依存を削る | 時計を引数にする |
| Decider / Reducer | 状態とイベントの分離 | `decide(state, command)` |
| Plan / Execute | 実行内容をデータにする | `Vec<Action>` を Shell が実行 |
| Parse, Don't Validate | 入口で型に変換 | `GroupSize::new` |
| Make illegal states unrepresentable | 不正な状態を型で排除 | `VerifiedEmail`、`sealed` |
| Locality of Behavior | 変更に必要なコードを近くに置く | 取消スライス |

## 関数合成

```java
static long price(Order order) {
    var subtotal = subtotal(order);
    var discounted = applyDiscount(subtotal);
    return applyTax(discounted);
}
```

各関数を Spring Bean や interface にする必要はない。通常のメソッドで合成できる。

## 代数的データ型（ADT）

```java
sealed interface Payment {
    record Pending() implements Payment {}
    record Paid(String transactionId) implements Payment {}
    record Cancelled(String reason) implements Payment {}
}

String describe(Payment payment) {
    return switch (payment) {
        case Payment.Pending p -> "pending";
        case Payment.Paid p -> p.transactionId();
        case Payment.Cancelled p -> p.reason();
    };
}
```

`paid` と `cancelled` が同時に成立する状態を作れない。`switch` に `default` を置かなければ、状態を増やしたときにコンパイルが失敗する。

Python では `Union` と `match`、Rust では `enum` と `match`、Go では型付きの構造体と `switch` で近い表現になる。

## Result と Railway Oriented Programming

失敗を例外ではなく値で返すと、呼び出し側は「失敗したときに何をするか」を強制される。最初の失敗で以降をスキップする処理（ROP）と相性がよい。

```rust
fn validate(order: UnvalidatedOrder) -> Result<ValidatedOrder, ValidationError> {
    let id = OrderId::new(order.order_id)?;
    let address = check_address(&order.address)?;
    Ok(ValidatedOrder { id, address })
}
```

注意: I/O の障害まで業務上の拒否にまとめると、再試行できるかどうかが失われる。**ドメインの拒否**と**インフラの失敗**は別の型にする。

## Dependency Rejection

依存を注入する前に、依存そのものを引数にできないか考える。

```java
// Before: Clock を Mock する
var now = clock.instant();

// After: 時刻を引数にする
static Decision decide(Order order, Instant now) { ... }
```

Mock を減らしたいなら、interface を増やすより効果的なことが多い。ただし、DB の競合解決やロックは Shell に残る。

## Decider / Reducer

`decide(state, command) -> events` と `evolve(state, event) -> state` に分ける。イベントソーシングを採用しなくても、純粋な状態遷移関数として通常の DB アプリに使える。

```java
static State evolve(State current, Event event) {
    return switch (event) {
        case Paid ignored -> State.PAID;
        case Shipped ignored -> State.SHIPPED;
        case Cancelled ignored -> State.CANCELLED;
    };
}
```

不正な遷移は `decide` 側で拒否する。`evolve` は「イベントが起きた後の状態」だけを計算する。

## Plan / Execute

実行する内容をデータにすると、Dry Run、監査ログ、再実行、計画だけのテストができる。

```java
sealed interface Action {
    record Refund(long orderId, long yen) implements Action {}
    record ReleaseStock(long orderId) implements Action {}
    record Notify(long orderId) implements Action {}
}

static List<Action> plan(Order order) {
    return List.of(new Refund(order.id(), order.amountYen()),
                   new ReleaseStock(order.id()),
                   new Notify(order.id()));
}
```

Executor（Shell）が `Action` を実行する。外部副作用の冪等性は Executor 側で設計する。

## Parse, Don't Validate

```rust
pub struct GroupSize(u32);

impl GroupSize {
    pub fn new(seats: u32) -> Result<Self, Refusal> {
        if seats < 1 { return Err(Refusal::InvalidGroup); }
        Ok(Self(seats))
    }
}
```

検証を通った値だけが `GroupSize` になる。以降の関数は「0 でないこと」を再確認しなくてよい。時間で変わる在庫・権限は、利用時点で再確認が必要。

## 注意点

- 型を増やしすぎると、変換コードばかりになる。業務上の意味が違う境界だけ型を分ける。
- `frozen` や `record` の不変性は浅い。可変コレクションを持つなら防御的コピーが要る。
- 純粋関数にしても、並行更新の正しさは保証されない。ロック・条件付き UPDATE・一意制約は Shell の設計。
- 関数型の道具は目的ではない。「どの判断を、どの入力で、どう検証するか」を先に決める。
