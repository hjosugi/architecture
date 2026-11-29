# Go実装

`go/` は標準ライブラリだけで純粋コアを実装する。

```bash
cd go
go test ./...
go run ./cmd/demo
```

- `core/ticket.go`: `DecideCancel(order, nowSecs)`
- `core/booking.go`: `Lite` / `WorkshopSlot` / `Aggregate` / `Decide`
- `core/order.go`: 不変の `OrderRecord` と状態遷移
- `cmd/demo/main.go`: 代表値の表示

設計の説明は [Goで設計する](https://hjosugi.github.io/architecture/languages/go/) を参照。
