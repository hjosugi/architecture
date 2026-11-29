# Rustで設計する

Rust 版は、外部クレートに依存しない純粋コアと、その動作を確認する小さな CLI で構成する。`cargo test` だけで、取消の返金額、予約 4 方式、注文状態の遷移を検証できる。DB も HTTP も起動しない。

## 構成

| ファイル | 内容 |
| --- | --- |
| [`rust/src/ticket.rs`](https://github.com/hjosugi/architecture/blob/main/rust/src/ticket.rs) | 注文取消の純粋関数 `decide(order, now_secs)` |
| [`rust/src/booking.rs`](https://github.com/hjosugi/architecture/blob/main/rust/src/booking.rs) | 予約の `lite` / `aggregate` / `decide` |
| [`rust/src/order.rs`](https://github.com/hjosugi/architecture/blob/main/rust/src/order.rs) | 注文状態の遷移（不変の `OrderRecord`） |
| [`rust/src/main.rs`](https://github.com/hjosugi/architecture/blob/main/rust/src/main.rs) | 代表的な値を表示するデモ |
| `rust/Cargo.toml` | 依存なし、edition 2021 |

## 取消の判断

```rust
pub fn decide(order: &Order, now_secs: i64) -> Decision {
    if order.state == OrderState::Cancelled {
        return Decision::AlreadyCancelled;
    }
    if order.state == OrderState::Shipped {
        return Decision::Reject { reason: Rejection::AlreadyShipped };
    }
    let elapsed = now_secs - order.placed_at_secs;
    let refund_yen = if elapsed < DAY_SECS {
        order.amount_yen
    } else {
        order.amount_yen * 80 / 100
    };
    Decision::Approve { refund_yen }
}
```

`Decision` は `Approve` / `Reject` / `AlreadyCancelled` の enum。呼び出し側は `match` で網羅的に扱う。`now_secs` を引数にしているので、時計の Mock は要らない。

## 予約の 4 方式

`lite`（手続き）、`WorkshopSlot`（集約）、`aggregate`（集約のラッパー）、`decide`（ADT を返す純粋関数）を同じファイルに置く。`GroupSize::new` は 0 を拒否する Smart Constructor で、以降の関数は「1 以上」を再確認しない。

## 状態遷移

`OrderRecord` は `Copy` の不変値で、`confirm` / `begin_payment` / `settle` / `cancel` が新しい値を返す。支払い済みの取消は `Err(Failure::InvalidTransition)` になる。応答喪失後の再送は `begin_payment` を再度呼んでも `PaymentPending` のままで、`settle` で確定できる。

## 実行

```bash
cargo test --manifest-path rust/Cargo.toml
cargo run --manifest-path rust/Cargo.toml
```

`cargo run` は取消の境界、予約の拒否、注文の合計と状態を表示する。

## Functional DDD として読む

Rust の `enum` は判別共用体、`struct` は直積型、`match` は網羅的な分岐を与える。`newtype` で ID の取り違えを防ぎ、所有権で「変換後の古い値」を使えないようにできる。詳しくは [Functional DDD](../fcis/functional-ddd.md) を参照。

## 範囲

この Rust 版は**純粋コアの実装**である。HTTP API、SQLite、Spring 相当の DI、別プロセスの決済は含まない。それらは [Java](java.md) と [Python](python.md) の実装で確認する。Rust で Shell まで広げる場合も、`decide` をそのまま呼び、永続化とロックを別の層に置けばよい。
