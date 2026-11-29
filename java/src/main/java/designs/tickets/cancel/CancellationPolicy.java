package designs.tickets.cancel;

import java.time.Duration;
import java.time.Instant;

final class CancellationPolicy {
    enum State { PAID, SHIPPED, CANCELLED }
    record Order(State state, int paidYen, Instant placedAt) {}

    sealed interface Decision permits Approve, Reject, AlreadyCancelled {}
    record Approve(int refundYen) implements Decision {}
    record Reject(String reason) implements Decision {}
    record AlreadyCancelled() implements Decision {}

    static Decision decide(Order order, Instant now) {
        return switch (order.state()) {
            case CANCELLED -> new AlreadyCancelled();
            case SHIPPED -> new Reject("already_shipped");
            case PAID -> {
                var age = Duration.between(order.placedAt(), now);
                if (age.isNegative()) yield new Reject("clock_before_order");
                int refund = age.compareTo(Duration.ofHours(24)) < 0
                        ? order.paidYen() : (int) (order.paidYen() * 4L / 5);
                yield new Approve(refund);
            }
        };
    }
}
