package designs.shipping;

import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.*;

@RestController
public class Shipping {
    private final JdbcClient db;
    Shipping(JdbcClient db) { this.db = db; }

    public void schedule(String checkoutId) {
        db.sql("MERGE INTO shipments(checkout_id) KEY(checkout_id) VALUES (?)").param(checkoutId).update();
    }

    @GetMapping("/shipments/{id}")
    ResponseEntity<?> find(@PathVariable String id) {
        var scheduled = db.sql("SELECT checkout_id FROM shipments WHERE checkout_id=?").param(id).query(String.class).optional();
        if (scheduled.isEmpty()) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(Map.of("checkoutId", id, "state", "SCHEDULED"));
    }
}
