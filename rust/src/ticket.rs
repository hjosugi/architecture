//! The cancellation rule from the article, as a pure function.
//!
//! `decide` takes an immutable order and an epoch timestamp. It does not read
//! the clock, the database or a payment API, so the boundary tests need no
//! mocks. The shell is responsible for loading the order, persisting the
//! credit and making the operation idempotent.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum OrderState {
    Paid,
    Shipped,
    Cancelled,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Order {
    pub order_id: u64,
    pub amount_yen: i64,
    pub placed_at_secs: i64,
    pub state: OrderState,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision {
    Approve { refund_yen: i64 },
    Reject { reason: Rejection },
    AlreadyCancelled,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Rejection {
    AlreadyShipped,
    InvalidAmount,
    InvalidTime,
}

const DAY_SECS: i64 = 24 * 60 * 60;

/// Full refund before 24 hours, 80% (floored to whole yen) from 24 hours.
pub fn decide(order: &Order, now_secs: i64) -> Decision {
    if order.state == OrderState::Cancelled {
        return Decision::AlreadyCancelled;
    }
    if order.state == OrderState::Shipped {
        return Decision::Reject {
            reason: Rejection::AlreadyShipped,
        };
    }
    if order.amount_yen < 0 {
        return Decision::Reject {
            reason: Rejection::InvalidAmount,
        };
    }
    if now_secs < order.placed_at_secs {
        return Decision::Reject {
            reason: Rejection::InvalidTime,
        };
    }

    let elapsed = now_secs - order.placed_at_secs;
    let refund_yen = if elapsed < DAY_SECS {
        order.amount_yen
    } else {
        ((order.amount_yen as i128) * 80 / 100) as i64
    };
    Decision::Approve { refund_yen }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn paid(amount_yen: i64) -> Order {
        Order {
            order_id: 1,
            amount_yen,
            placed_at_secs: 0,
            state: OrderState::Paid,
        }
    }

    #[test]
    fn full_refund_before_24_hours() {
        assert_eq!(
            decide(&paid(1001), DAY_SECS - 1),
            Decision::Approve { refund_yen: 1001 }
        );
    }

    #[test]
    fn exactly_24_hours_is_discounted() {
        assert_eq!(
            decide(&paid(1001), DAY_SECS),
            Decision::Approve { refund_yen: 800 }
        );
    }

    #[test]
    fn small_amounts_floor_to_zero() {
        assert_eq!(
            decide(&paid(1), DAY_SECS),
            Decision::Approve { refund_yen: 0 }
        );
    }

    #[test]
    fn shipped_orders_are_refused() {
        let mut order = paid(1001);
        order.state = OrderState::Shipped;
        assert_eq!(
            decide(&order, 0),
            Decision::Reject {
                reason: Rejection::AlreadyShipped
            }
        );
    }

    #[test]
    fn repeated_cancellation_is_reported() {
        let mut order = paid(1001);
        order.state = OrderState::Cancelled;
        assert_eq!(decide(&order, 0), Decision::AlreadyCancelled);
    }

    #[test]
    fn clock_before_order_is_refused() {
        assert_eq!(
            decide(&paid(1001), -1),
            Decision::Reject {
                reason: Rejection::InvalidTime
            }
        );
    }
}
