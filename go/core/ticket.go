package core

// OrderState is the lifecycle position of a paid ticket order.
type OrderState string

const (
	Paid      OrderState = "PAID"
	Shipped   OrderState = "SHIPPED"
	Cancelled OrderState = "CANCELLED"
)

// Order is immutable; transitions are not modelled here, only the cancel
// decision.
type Order struct {
	ID         uint64
	AmountYen  int64
	PlacedAt   int64 // epoch seconds
	State      OrderState
}

// Decision is an algebraic result: approved, rejected or already done.
type Decision struct {
	RefundYen int64
	Reason    string
	Done      bool
}

// Approved reports whether the cancellation was accepted.
func (d Decision) Approved() bool { return d.Reason == "" && !d.Done }

const daySecs int64 = 24 * 60 * 60

// DecideCancel is pure: it takes the order and the clock as values.
func DecideCancel(order Order, nowSecs int64) Decision {
	if order.State == Cancelled {
		return Decision{Done: true}
	}
	if order.State == Shipped {
		return Decision{Reason: "already_shipped"}
	}
	if order.AmountYen < 0 {
		return Decision{Reason: "invalid_amount"}
	}
	if nowSecs < order.PlacedAt {
		return Decision{Reason: "invalid_time"}
	}
	elapsed := nowSecs - order.PlacedAt
	refund := order.AmountYen
	if elapsed >= daySecs {
		refund = order.AmountYen * 80 / 100
	}
	return Decision{RefundYen: refund}
}
