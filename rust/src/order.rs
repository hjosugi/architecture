//! Order state transitions for the checkout example.
//!
//! The value stays immutable: every transition returns a new `OrderRecord`,
//! and illegal transitions fail instead of mutating a flag.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Failure {
    InvalidTransition,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    Draft,
    Confirmed,
    PaymentPending,
    Paid,
    Declined,
    Cancelled,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PaymentOutcome {
    Approved,
    Declined,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OrderRecord {
    pub order_id: u64,
    pub units: u32,
    pub unit_yen: i64,
    pub state: State,
}

impl OrderRecord {
    pub fn new(order_id: u64, units: u32, unit_yen: i64) -> Self {
        Self {
            order_id,
            units,
            unit_yen,
            state: State::Draft,
        }
    }

    /// 10% off from ten units, floored to whole yen.
    pub fn total_yen(&self) -> i64 {
        let subtotal = self.units as i64 * self.unit_yen;
        if self.units >= 10 {
            subtotal - subtotal / 10
        } else {
            subtotal
        }
    }

    pub fn confirm(self) -> Result<Self, Failure> {
        match self.state {
            State::Confirmed => Ok(self),
            State::Draft => Ok(self.move_to(State::Confirmed)),
            _ => Err(Failure::InvalidTransition),
        }
    }

    pub fn cancel(self) -> Result<Self, Failure> {
        match self.state {
            State::Cancelled => Ok(self),
            State::Draft | State::Confirmed => Ok(self.move_to(State::Cancelled)),
            _ => Err(Failure::InvalidTransition),
        }
    }

    pub fn begin_payment(self) -> Result<Self, Failure> {
        match self.state {
            State::Confirmed => Ok(self.move_to(State::PaymentPending)),
            State::PaymentPending | State::Paid | State::Declined => Ok(self),
            _ => Err(Failure::InvalidTransition),
        }
    }

    pub fn settle(self, outcome: PaymentOutcome) -> Result<Self, Failure> {
        let next = match outcome {
            PaymentOutcome::Approved => State::Paid,
            PaymentOutcome::Declined => State::Declined,
        };
        if self.state == next {
            return Ok(self);
        }
        if self.state != State::PaymentPending {
            return Err(Failure::InvalidTransition);
        }
        Ok(self.move_to(next))
    }

    fn move_to(mut self, next: State) -> Self {
        self.state = next;
        self
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn volume_discount_is_floored() {
        assert_eq!(OrderRecord::new(1, 2, 4800).total_yen(), 9600);
        assert_eq!(OrderRecord::new(1, 10, 1001).total_yen(), 9009);
    }

    #[test]
    fn paid_orders_cannot_be_cancelled() {
        let order = OrderRecord::new(1, 2, 4800)
            .confirm()
            .unwrap()
            .begin_payment()
            .unwrap()
            .settle(PaymentOutcome::Approved)
            .unwrap();
        assert_eq!(order.state, State::Paid);
        assert_eq!(order.cancel(), Err(Failure::InvalidTransition));
    }

    #[test]
    fn cancellation_is_idempotent() {
        let order = OrderRecord::new(1, 2, 4800)
            .cancel()
            .unwrap()
            .cancel()
            .unwrap();
        assert_eq!(order.state, State::Cancelled);
    }

    #[test]
    fn payment_can_be_retried_after_a_lost_reply() {
        let pending = OrderRecord::new(1, 2, 4800)
            .confirm()
            .unwrap()
            .begin_payment()
            .unwrap();
        let again = pending.begin_payment().unwrap();
        assert_eq!(again.state, State::PaymentPending);
        assert_eq!(
            again.settle(PaymentOutcome::Approved).unwrap().state,
            State::Paid
        );
    }
}
