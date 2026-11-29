package core

import "testing"

func TestStylesAgree(t *testing.T) {
	if got, refusal := Lite(6, 2, 2); refusal != "" || got != 4 {
		t.Fatalf("Lite = %d, %q", got, refusal)
	}
	if got, refusal := Aggregate(6, 2, 2); refusal != "" || got != 4 {
		t.Fatalf("Aggregate = %d, %q", got, refusal)
	}
	if got := Decide(6, 2, 2); !got.Reserved() || got.Remaining != 4 {
		t.Fatalf("Decide = %+v", got)
	}
}

func TestPerWorkshopLimit(t *testing.T) {
	if got, refusal := Lite(8, 4, 3); refusal != "" || got != 5 {
		t.Fatalf("Lite = %d, %q", got, refusal)
	}
	if _, refusal := Lite(6, 2, 3); refusal != InvalidGroup {
		t.Fatalf("Lite refusal = %q", refusal)
	}
	if got := Decide(6, 2, 3); got.Refusal != InvalidGroup {
		t.Fatalf("Decide = %+v", got)
	}
}

func TestLastSeat(t *testing.T) {
	if _, refusal := Lite(1, 2, 2); refusal != SoldOut {
		t.Fatalf("Lite refusal = %q", refusal)
	}
	if got := Decide(1, 2, 2); got.Refusal != SoldOut {
		t.Fatalf("Decide = %+v", got)
	}
}

func TestZeroSeats(t *testing.T) {
	if _, refusal := NewGroupSize(0); refusal != InvalidGroup {
		t.Fatalf("NewGroupSize refusal = %q", refusal)
	}
	if got := Decide(5, 4, 0); got.Refusal != InvalidGroup {
		t.Fatalf("Decide = %+v", got)
	}
}
