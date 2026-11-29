package designs.notification;

import java.util.Map;
import designs.checkout.CheckoutCompleted;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.web.bind.annotation.*;

@RestController
class Confirmations {
    private final JdbcClient db;
    Confirmations(JdbcClient db) { this.db = db; }

    @ApplicationModuleListener(id = "notification.checkout-confirmation")
    void record(CheckoutCompleted event) {
        db.sql("MERGE INTO confirmation_mailbox(checkout_id) KEY(checkout_id) VALUES (?)").param(event.checkoutId()).update();
    }

    @GetMapping("/notifications/{id}")
    ResponseEntity<?> confirmation(@PathVariable String id) {
        var row = db.sql("SELECT checkout_id FROM confirmation_mailbox WHERE checkout_id=?").param(id).query(String.class).optional();
        if (row.isEmpty()) return ResponseEntity.notFound().build();
        return ResponseEntity.ok(Map.of("checkoutId", id, "state", "RECORDED"));
    }
}
