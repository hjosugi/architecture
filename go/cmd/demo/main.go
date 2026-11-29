package main

import (
	"fmt"

	core "github.com/hjosugi/architecture/go/core"
)

func main() {
	fmt.Println("--- cancellation ---")
	for _, tc := range []struct {
		label string
		now   int64
	}{
		{"before 24h", 24*60*60 - 1},
		{"exactly 24h", 24 * 60 * 60},
	} {
		d := core.DecideCancel(core.Order{ID: 1, AmountYen: 1001, PlacedAt: 0, State: core.Paid}, tc.now)
		fmt.Printf("%12s: refund=%d approved=%v\n", tc.label, d.RefundYen, d.Approved())
	}

	fmt.Println("\n--- booking styles ---")
	fmt.Println("Lite(6,2,2)      =", must(core.Lite(6, 2, 2)))
	fmt.Println("Aggregate(6,2,2) =", must(core.Aggregate(6, 2, 2)))
	fmt.Println("Decide(1,2,2)    =", core.Decide(1, 2, 2).Refusal)

	fmt.Println("\n--- checkout ---")
	order, _ := core.NewOrder(7, 10, 1001).Confirm()
	order, _ = order.BeginPayment()
	order, _ = order.Settle(core.Approved)
	fmt.Printf("total=%d state=%s\n", order.TotalYen(), order.State)
	_, err := order.Cancel()
	fmt.Println("cancel after payment =", err)
}

func must(remaining uint32, refusal core.Refusal) string {
	return fmt.Sprintf("remaining=%d refusal=%q", remaining, refusal)
}
