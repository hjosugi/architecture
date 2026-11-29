package designs.inventory;

import java.util.Map;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
public class KitStock {
    private final JdbcClient db;
    KitStock(JdbcClient db) { this.db = db; }

    @Transactional
    public boolean hold(String id, int units) {
        if (units <= 0) throw new IllegalArgumentException("units must be positive");
        int available = lockedCount();
        var existing = db.sql("SELECT units, active FROM kit_holds WHERE checkout_id=?").param(id)
                .query((rs, n) -> new Hold(rs.getInt(1), rs.getBoolean(2))).optional();
        if (existing.isPresent()) {
            if (existing.get().units != units) throw new IllegalStateException("Hold quantity changed");
            return existing.get().active;
        }
        if (available < units) return false;
        db.sql("UPDATE kit_stock SET available=available-? WHERE sku='workshop-kit'").param(units).update();
        db.sql("INSERT INTO kit_holds VALUES (?, ?, TRUE)").params(id, units).update();
        return true;
    }

    @Transactional
    public void release(String id) {
        lockedCount();
        var held = db.sql("SELECT units FROM kit_holds WHERE checkout_id=? AND active").param(id).query(Integer.class).optional();
        if (held.isEmpty()) return;
        db.sql("UPDATE kit_holds SET active=FALSE WHERE checkout_id=?").param(id).update();
        db.sql("UPDATE kit_stock SET available=available+? WHERE sku='workshop-kit'").param(held.get()).update();
    }

    private int lockedCount() {
        return db.sql("SELECT available FROM kit_stock WHERE sku='workshop-kit' FOR UPDATE").query(Integer.class).single();
    }

    @GetMapping("/inventory/workshop-kit")
    Map<String, Integer> availability() {
        return Map.of("available", db.sql("SELECT available FROM kit_stock WHERE sku='workshop-kit'").query(Integer.class).single());
    }

    private record Hold(int units, boolean active) {}
}
