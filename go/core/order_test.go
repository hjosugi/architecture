package core

import "testing"

func TestVolumeDiscount(t *testing.T) {
	if got := NewOrder(1, 2, 4800).TotalYen(); got != 9600 {
		t.Fatalf("total = %d", got)
	}
	if got := NewOrder(1, 10, 1001).TotalYen(); got != 9009 {
		t.Fatalf("total = %d", got)
	}
}

func TestPaidOrderCannotBeCancelled(t *testing.T) {
	order, err := NewOrder(1, 2, 4800).Confirm()
	if err != nil {
		t.Fatal(err)
	}
	order, err = order.BeginPayment()
	if err != nil {
		t.Fatal(err)
	}
	order, err = order.Settle(Approved)
	if err != nil {
		t.Fatal(err)
	}
	if order.State != OrderPaid {
		t.Fatalf("state = %s", order.State)
	}
	if _, err := order.Cancel(); err != ErrInvalidTransition {
		t.Fatalf("cancel error = %v", err)
	}
}

func TestPaymentRetryAfterLostReply(t *testing.T) {
	order, _ := NewOrder(1, 2, 4800).Confirm()
	pending, err := order.BeginPayment()
	if err != nil {
		t.Fatal(err)
	}
	again, err := pending.BeginPayment()
	if err != nil {
		t.Fatal(err)
	}
	if again.State != PaymentPending {
		t.Fatalf("state = %s", again.State)
	}
	paid, err := again.Settle(Approved)
	if err != nil {
		t.Fatal(err)
	}
	if paid.State != OrderPaid {
		t.Fatalf("state = %s", paid.State)
	}
}
