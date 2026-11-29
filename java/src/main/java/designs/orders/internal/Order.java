package designs.orders.internal;

import designs.orders.OrderFailure;

record Order(String orderId, int units, int unitYen, State state) {
    enum State { DRAFT, CONFIRMED, PAYMENT_PENDING, PAID, DECLINED, CANCELLED }

    int totalYen() {
        int subtotal = units * unitYen;
        return units >= 10 ? subtotal - subtotal / 10 : subtotal;
    }

    Order confirm() {
        if (state == State.CONFIRMED) return this;
        if (state != State.DRAFT) throw new OrderFailure("invalid_transition");
        return moveTo(State.CONFIRMED);
    }

    Order cancel() {
        if (state == State.CANCELLED) return this;
        if (state != State.DRAFT && state != State.CONFIRMED) throw new OrderFailure("invalid_transition");
        return moveTo(State.CANCELLED);
    }

    Order beginPayment() {
        return switch (state) {
            case CONFIRMED -> moveTo(State.PAYMENT_PENDING);
            case PAYMENT_PENDING, PAID, DECLINED -> this;
            default -> throw new OrderFailure("invalid_transition");
        };
    }

    Order settle(PaymentGateway.Outcome outcome) {
        State next = outcome == PaymentGateway.Outcome.APPROVED ? State.PAID : State.DECLINED;
        if (state == next) return this;
        if (state != State.PAYMENT_PENDING) throw new OrderFailure("invalid_transition");
        return moveTo(next);
    }

    private Order moveTo(State next) { return new Order(orderId, units, unitYen, next); }
}
