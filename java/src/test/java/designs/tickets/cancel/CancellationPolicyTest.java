package designs.tickets.cancel;

import static designs.tickets.cancel.CancellationPolicy.*;
import static org.junit.jupiter.api.Assertions.assertEquals;
import java.time.Instant;
import org.junit.jupiter.api.Test;

class CancellationPolicyTest {
    private final Instant placed = Instant.parse("2026-01-01T00:00:00Z");
    private final Order paid = new Order(State.PAID, 1001, placed);

    @Test void theLastNanosecondBefore24HoursStillGetsTheFullAmount() {
        assertEquals(new Approve(1001), decide(paid, placed.plusSeconds(86400).minusNanos(1)));
    }
    @Test void exactly24HoursUsesWholeYenAndRoundsDown() {
        assertEquals(new Approve(800), decide(paid, placed.plusSeconds(86400)));
        assertEquals(new Approve(0), decide(new Order(State.PAID, 1, placed), placed.plusSeconds(86401)));
    }
    @Test void aClockBeforeTheOrderIsRejected() {
        assertEquals(new Reject("clock_before_order"), decide(paid, placed.minusNanos(1)));
    }
    @Test void shippedAndPreviouslyCancelledHaveDifferentOutcomes() {
        assertEquals(new Reject("already_shipped"), decide(new Order(State.SHIPPED, 1001, placed), placed));
        assertEquals(new AlreadyCancelled(), decide(new Order(State.CANCELLED, 1001, placed), placed));
    }
}
