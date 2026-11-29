// Package core holds the pure business rules from the lab. Nothing here reads
// the clock, a database or the network; callers pass values in and get values
// back.
package core

// Refusal is a business rejection, not an error in the Go sense.
type Refusal string

const (
	InvalidGroup Refusal = "invalid_group"
	SoldOut      Refusal = "sold_out"
)

// Outcome is the result of a reservation decision.
type Outcome struct {
	Remaining uint32
	Refusal   Refusal
}

func (o Outcome) Reserved() bool { return o.Refusal == "" }

// Lite is the transaction-script style: the caller keeps the rule and the row
// together.
func Lite(remaining, limit, seats uint32) (uint32, Refusal) {
	if seats < 1 || seats > limit {
		return 0, InvalidGroup
	}
	if seats > remaining {
		return 0, SoldOut
	}
	return remaining - seats, ""
}

// WorkshopSlot is the aggregate style: a small value owns its remaining seats.
type WorkshopSlot struct {
	Remaining uint32
	Limit     uint32
}

func (s *WorkshopSlot) Reserve(seats uint32) Refusal {
	if seats < 1 || seats > s.Limit {
		return InvalidGroup
	}
	if seats > s.Remaining {
		return SoldOut
	}
	s.Remaining -= seats
	return ""
}

// Aggregate runs the rule on a copy so the input stays unchanged.
func Aggregate(remaining, limit, seats uint32) (uint32, Refusal) {
	slot := WorkshopSlot{Remaining: remaining, Limit: limit}
	if refusal := slot.Reserve(seats); refusal != "" {
		return 0, refusal
	}
	return slot.Remaining, ""
}

// GroupSize is a parsed value: construction fails for zero.
type GroupSize struct {
	Seats uint32
}

func NewGroupSize(seats uint32) (GroupSize, Refusal) {
	if seats < 1 {
		return GroupSize{}, InvalidGroup
	}
	return GroupSize{Seats: seats}, ""
}

// Decide is the pure decision. It takes values and returns a value.
func Decide(remaining, limit, seats uint32) Outcome {
	if seats < 1 || seats > limit {
		return Outcome{Refusal: InvalidGroup}
	}
	group, refusal := NewGroupSize(seats)
	if refusal != "" {
		return Outcome{Refusal: refusal}
	}
	if group.Seats > remaining {
		return Outcome{Refusal: SoldOut}
	}
	return Outcome{Remaining: remaining - group.Seats}
}
