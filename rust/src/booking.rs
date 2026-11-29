//! Seat reservation rules, written four ways so the trade-offs are visible.
//!
//! The shared contract is: one reservation may take at most `limit` seats and
//! may not exceed the remaining seats. The four functions return the new
//! remaining count or a refusal. Persistence and locking stay in the shell.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refusal {
    InvalidGroup,
    SoldOut,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Outcome {
    Reserved { remaining: u32 },
    Refused { reason: Refusal },
}

/// Transaction-script style: the caller keeps the row and the rule together.
pub fn lite(remaining: u32, limit: u32, seats: u32) -> Result<u32, Refusal> {
    if seats < 1 || seats > limit {
        return Err(Refusal::InvalidGroup);
    }
    if seats > remaining {
        return Err(Refusal::SoldOut);
    }
    Ok(remaining - seats)
}

/// Aggregate style: a small value owns its remaining seats.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WorkshopSlot {
    remaining: u32,
    limit: u32,
}

impl WorkshopSlot {
    pub fn new(remaining: u32, limit: u32) -> Self {
        Self { remaining, limit }
    }

    pub fn remaining(&self) -> u32 {
        self.remaining
    }

    pub fn reserve(&mut self, seats: u32) -> Result<(), Refusal> {
        if seats < 1 || seats > self.limit {
            return Err(Refusal::InvalidGroup);
        }
        if seats > self.remaining {
            return Err(Refusal::SoldOut);
        }
        self.remaining -= seats;
        Ok(())
    }
}

/// Aggregate wrapper that keeps the original value unchanged.
pub fn aggregate(remaining: u32, limit: u32, seats: u32) -> Result<u32, Refusal> {
    let mut slot = WorkshopSlot::new(remaining, limit);
    slot.reserve(seats)?;
    Ok(slot.remaining())
}

/// A parsed group size. Construction fails for zero, so later stages never
/// have to re-check it. This is "parse, don't validate".
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct GroupSize(u32);

impl GroupSize {
    pub fn new(seats: u32) -> Result<Self, Refusal> {
        if seats < 1 {
            return Err(Refusal::InvalidGroup);
        }
        Ok(Self(seats))
    }

    pub fn seats(self) -> u32 {
        self.0
    }
}

/// The pure decision. It takes values and returns a value; no I/O.
pub fn decide(remaining: u32, limit: u32, seats: u32) -> Outcome {
    if seats < 1 || seats > limit {
        return Outcome::Refused {
            reason: Refusal::InvalidGroup,
        };
    }
    match GroupSize::new(seats) {
        Err(reason) => Outcome::Refused { reason },
        Ok(group) if group.seats() > remaining => Outcome::Refused {
            reason: Refusal::SoldOut,
        },
        Ok(group) => Outcome::Reserved {
            remaining: remaining - group.seats(),
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_styles_agree_on_the_happy_path() {
        assert_eq!(lite(6, 2, 2), Ok(4));
        assert_eq!(aggregate(6, 2, 2), Ok(4));
        assert_eq!(
            decide(6, 2, 2),
            Outcome::Reserved { remaining: 4 }
        );
    }

    #[test]
    fn limits_are_per_workshop() {
        assert_eq!(lite(8, 4, 3), Ok(5));
        assert_eq!(lite(6, 2, 3), Err(Refusal::InvalidGroup));
        assert_eq!(
            decide(6, 2, 3),
            Outcome::Refused {
                reason: Refusal::InvalidGroup
            }
        );
    }

    #[test]
    fn the_last_seat_allows_exactly_one_winner() {
        assert_eq!(lite(1, 2, 2), Err(Refusal::SoldOut));
        assert_eq!(
            decide(1, 2, 2),
            Outcome::Refused {
                reason: Refusal::SoldOut
            }
        );
    }

    #[test]
    fn zero_seats_is_refused() {
        assert_eq!(GroupSize::new(0), Err(Refusal::InvalidGroup));
        assert_eq!(
            decide(5, 4, 0),
            Outcome::Refused {
                reason: Refusal::InvalidGroup
            }
        );
    }
}
