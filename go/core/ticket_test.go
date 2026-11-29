package core

import "testing"

func paid(amount int64) Order {
	return Order{ID: 1, AmountYen: amount, PlacedAt: 0, State: Paid}
}

func TestFullRefundBefore24h(t *testing.T) {
	got := DecideCancel(paid(1001), daySecs-1)
	if !got.Approved() || got.RefundYen != 1001 {
		t.Fatalf("decision = %+v", got)
	}
}

func TestExactly24hIsDiscounted(t *testing.T) {
	got := DecideCancel(paid(1001), daySecs)
	if !got.Approved() || got.RefundYen != 800 {
		t.Fatalf("decision = %+v", got)
	}
}

func TestSmallAmountFloorsToZero(t *testing.T) {
	got := DecideCancel(paid(1), daySecs)
	if !got.Approved() || got.RefundYen != 0 {
		t.Fatalf("decision = %+v", got)
	}
}

func TestShippedOrderIsRefused(t *testing.T) {
	order := paid(1001)
	order.State = Shipped
	if got := DecideCancel(order, 0); got.Reason != "already_shipped" {
		t.Fatalf("decision = %+v", got)
	}
}

func TestRepeatedCancelIsDone(t *testing.T) {
	order := paid(1001)
	order.State = Cancelled
	if got := DecideCancel(order, 0); !got.Done {
		t.Fatalf("decision = %+v", got)
	}
}
