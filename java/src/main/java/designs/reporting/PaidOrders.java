package designs.reporting;

import java.util.Map;
import designs.orders.OrderPaid;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.event.EventListener;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.web.bind.annotation.*;

@RestController
class PaidOrders {
    private static final Logger log = LoggerFactory.getLogger(PaidOrders.class);
    private final JdbcClient db;
    PaidOrders(JdbcClient db) { this.db = db; }

    @EventListener
    void observe(OrderPaid paid) {
        log.info("Observed order payment transition for {}", paid.orderId());
    }

    @ApplicationModuleListener(id = "reporting.paid-order")
    void project(OrderPaid paid) {
        db.sql("MERGE INTO paid_orders(order_id, total_yen) KEY(order_id) VALUES (?, ?)")
                .params(paid.orderId(), paid.totalYen()).update();
    }

    @GetMapping("/reports/orders/{id}")
    ResponseEntity<?> read(@PathVariable String id) {
        var total = db.sql("SELECT total_yen FROM paid_orders WHERE order_id=?").param(id).query(Integer.class).optional();
        if (total.isEmpty()) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(Map.of("orderId", id, "totalYen", total.get()));
    }
}
