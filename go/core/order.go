package core

import "errors"

// ErrInvalidTransition is returned for a forbidden state change.
var ErrInvalidTransition = errors.New("invalid_transition")

// State is the checkout order position.
type State string

const (
	Draft          State = "DRAFT"
	Confirmed      State = "CONFIRMED"
	PaymentPending State = "PAYMENT_PENDING"
	OrderPaid      State = "PAID"
	Declined       State = "DECLINED"
	OrderCancelled State = "CANCELLED"
)

// PaymentOutcome is the external decision.
type PaymentOutcome string

const (
	Approved PaymentOutcome = "APPROVED"
	Denied   PaymentOutcome = "DECLINED"
)

// OrderRecord is immutable: transitions return new values.
type OrderRecord struct {
	ID       uint64
	Units    uint32
	UnitYen  int64
	State    State
}

func NewOrder(id uint64, units uint32, unitYen int64) OrderRecord {
	return OrderRecord{ID: id, Units: units, UnitYen: unitYen, State: Draft}
}

// TotalYen applies 10% off from ten units, floored to whole yen.
func (o OrderRecord) TotalYen() int64 {
	subtotal := int64(o.Units) * o.UnitYen
	if o.Units >= 10 {
		return subtotal - subtotal/10
	}
	return subtotal
}

func (o OrderRecord) Confirm() (OrderRecord, error) {
	switch o.State {
	case Confirmed:
		return o, nil
	case Draft:
		o.State = Confirmed
		return o, nil
	default:
		return o, ErrInvalidTransition
	}
}

func (o OrderRecord) Cancel() (OrderRecord, error) {
	switch o.State {
	case OrderCancelled:
		return o, nil
	case Draft, Confirmed:
		o.State = OrderCancelled
		return o, nil
	default:
		return o, ErrInvalidTransition
	}
}

func (o OrderRecord) BeginPayment() (OrderRecord, error) {
	switch o.State {
	case Confirmed:
		o.State = PaymentPending
		return o, nil
	case PaymentPending, OrderPaid, Declined:
		return o, nil
	default:
		return o, ErrInvalidTransition
	}
}

func (o OrderRecord) Settle(outcome PaymentOutcome) (OrderRecord, error) {
	next := OrderPaid
	if outcome == Denied {
		next = Declined
	}
	if o.State == next {
		return o, nil
	}
	if o.State != PaymentPending {
		return o, ErrInvalidTransition
	}
	o.State = next
	return o, nil
}
