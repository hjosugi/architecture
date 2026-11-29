# Rust実装

`rust/` は依存なしの Cargo クレートで、注文取消・座席予約・注文状態の純粋コアを実装する。

```bash
cargo test --manifest-path rust/Cargo.toml
cargo run --manifest-path rust/Cargo.toml
```

- `src/ticket.rs`: `decide(&Order, now_secs) -> Decision`
- `src/booking.rs`: `lite` / `WorkshopSlot` / `aggregate` / `decide`
- `src/order.rs`: 不変の `OrderRecord` と状態遷移
- `src/main.rs`: 代表値の表示

設計の説明は [Rustで設計する](https://hjosugi.github.io/architecture/languages/rust/) を参照。
