package designs.tickets.cancel;

import java.time.Instant;
import java.time.OffsetDateTime;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
class CancelTicketOrder {
    record Receipt(String orderId, int refundYen) {}
    static class Refused extends RuntimeException {
        Refused(String code) { super(code); }
    }

    private final JdbcClient jdbc;

    CancelTicketOrder(JdbcClient jdbc) { this.jdbc = jdbc; }

    @Transactional
    public Receipt execute(String id) {
        var order = jdbc.sql("SELECT state, paid_yen, placed_at FROM ticket_orders WHERE id = ? FOR UPDATE")
                .param(id).query((rs, row) -> new CancellationPolicy.Order(
                        CancellationPolicy.State.valueOf(rs.getString("state")), rs.getInt("paid_yen"),
                        rs.getObject("placed_at", OffsetDateTime.class).toInstant()))
                .optional().orElseThrow(() -> new Refused("unknown_order"));
        return switch (CancellationPolicy.decide(order, Instant.now())) {
            case CancellationPolicy.Reject rejected -> throw new Refused(rejected.reason());
            case CancellationPolicy.AlreadyCancelled replay -> new Receipt(id,
                    jdbc.sql("SELECT yen FROM ticket_credits WHERE order_id = ?").param(id).query(Integer.class).single());
            case CancellationPolicy.Approve approved -> {
                jdbc.sql("INSERT INTO ticket_credits(order_id, yen) VALUES (?, ?)").params(id, approved.refundYen()).update();
                jdbc.sql("UPDATE ticket_orders SET state = 'CANCELLED' WHERE id = ?").param(id).update();
                yield new Receipt(id, approved.refundYen());
            }
        };
    }
}
