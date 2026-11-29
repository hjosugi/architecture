# Goで設計する

Go 版は、標準ライブラリだけで純粋コアを実装する。`go test ./...` で取消・予約・注文状態を検証し、`go run ./cmd/demo` で代表値を表示する。

## 構成

| ファイル | 内容 |
| --- | --- |
| [`go/core/ticket.go`](https://github.com/hjosugi/architecture/blob/main/go/core/ticket.go) | 注文取消の `DecideCancel` |
| [`go/core/booking.go`](https://github.com/hjosugi/architecture/blob/main/go/core/booking.go) | 予約の `Lite` / `Aggregate` / `Decide` |
| [`go/core/order.go`](https://github.com/hjosugi/architecture/blob/main/go/core/order.go) | 注文状態の遷移 |
| [`go/cmd/demo/main.go`](https://github.com/hjosugi/architecture/blob/main/go/cmd/demo/main.go) | デモ |
| `go/go.mod` | 依存なし |

## 失敗を値で返す

Go には sealed 型がない。業務上の拒否は `Refusal`（型付き文字列）、判断結果は `Decision` / `Outcome` の構造体で表す。

```go
func DecideCancel(order Order, nowSecs int64) Decision {
	if order.State == Cancelled {
		return Decision{Done: true}
	}
	if order.State == Shipped {
		return Decision{Reason: "already_shipped"}
	}
	refund := order.AmountYen
	if nowSecs-order.PlacedAt >= daySecs {
		refund = order.AmountYen * 80 / 100
	}
	return Decision{RefundYen: refund}
}
```

`error` は「インフラの失敗や不正な遷移」に使い、業務上の拒否は値として返す。`ErrInvalidTransition` は状態遷移の誤りにだけ使う。

## 予約の 4 方式

`Lite`（手続き）、`WorkshopSlot`（集約）、`Aggregate`（コピーに対して集約を適用）、`Decide`（結果を値で返す）を同じパッケージに置く。Go の構造体は値渡しなので、`WorkshopSlot` をコピーして渡せば元の値は変わらない。

```go
func Aggregate(remaining, limit, seats uint32) (uint32, Refusal) {
	slot := WorkshopSlot{Remaining: remaining, Limit: limit}
	if refusal := slot.Reserve(seats); refusal != "" {
		return 0, refusal
	}
	return slot.Remaining, ""
}
```

## 網羅性の注意

Go の `switch` は網羅性をコンパイラが保証しない。状態を増やしたときの対応漏れは、テストと `default` の扱いで補う。Rust の `match` や Java の `sealed` + `switch` と比べると、型による強制は弱い。その分、実装が単純で読みやすい。

## 実行

```bash
cd go
go test ./...
go run ./cmd/demo
```

## 範囲

Go 版も純粋コアのみ。HTTP サーバー、DB、別プロセスの決済は含まない。必要なら `net/http` と `database/sql` を Shell として追加し、`core` の関数をそのまま呼ぶ。
