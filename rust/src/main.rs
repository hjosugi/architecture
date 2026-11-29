use designs::booking::{decide, aggregate, lite, Outcome, Refusal};
use designs::order::{OrderRecord, PaymentOutcome};
use designs::ticket::{decide as decide_cancel, Order, OrderState};

fn main() {
    let order = Order {
        order_id: 1,
        amount_yen: 1001,
        placed_at_secs: 0,
        state: OrderState::Paid,
    };
    println!("--- cancellation ---");
    for label in ["before 24h", "exactly 24h", "shipped", "already cancelled"] {
        let now = match label {
            "before 24h" => 24 * 60 * 60 - 1,
            "exactly 24h" => 24 * 60 * 60,
            _ => 0,
        };
        let mut sample = order;
        if label == "shipped" {
            sample.state = OrderState::Shipped;
        }
        if label == "already cancelled" {
            sample.state = OrderState::Cancelled;
        }
        println!("{label:>18}: {:?}", decide_cancel(&sample, now));
    }

    println!("\n--- booking styles ---");
    println!("lite(6, 2, 2)      = {:?}", lite(6, 2, 2));
    println!("aggregate(6, 2, 2) = {:?}", aggregate(6, 2, 2));
    println!("decide(1, 2, 2)    = {:?}", decide(1, 2, 2));

    let refused = decide(1, 2, 2);
    assert!(matches!(
        refused,
        Outcome::Refused {
            reason: Refusal::SoldOut
        }
    ));

    println!("\n--- checkout ---");
    let paid = OrderRecord::new(7, 10, 1001)
        .confirm()
        .and_then(|order| order.begin_payment())
        .and_then(|order| order.settle(PaymentOutcome::Approved))
        .expect("valid transition");
    println!("total={} state={:?}", paid.total_yen(), paid.state);
    println!("cancel after payment = {:?}", paid.cancel());
}
