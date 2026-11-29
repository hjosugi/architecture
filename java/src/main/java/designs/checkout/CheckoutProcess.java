package designs.checkout;

import designs.inventory.KitStock;
import designs.orders.CheckoutOrders;
import designs.orders.OrderFailure;
import designs.shipping.Shipping;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

@Service
class CheckoutProcess {
    enum Phase { STARTED, AWAITING_PAYMENT, COMPLETE, REJECTED_STOCK, REJECTED_PAYMENT }
    record Checkout(String id, int units, int unitYen, Phase phase) {}
    private final JdbcClient db;
    private final TransactionTemplate tx;
    private final CheckoutOrders orders;
    private final KitStock inventory;
    private final Shipping shipping;
    private final ApplicationEventPublisher events;

    CheckoutProcess(JdbcClient db, TransactionTemplate tx, CheckoutOrders orders, KitStock inventory,
                    Shipping shipping, ApplicationEventPublisher events) {
        this.db = db;
        this.tx = tx;
        this.orders = orders;
        this.inventory = inventory;
        this.shipping = shipping;
        this.events = events;
    }

    Checkout start(String id, int units, int price) {
        if (!id.matches("[A-Za-z0-9_-]{1,60}") || units < 1 || units > 50 || price < 1 || price > 100000)
            throw new OrderFailure("invalid_order");
        try {
            db.sql("INSERT INTO checkouts VALUES (?, ?, ?, 'STARTED')").params(id, units, price).update();
        } catch (DuplicateKeyException duplicate) {
            var prior = read(id, false);
            if (prior.units() != units || prior.unitYen() != price) throw new OrderFailure("key_conflict");
        }
        return resume(id);
    }

    Checkout resume(String id) {
        String orderId = "co_" + id;
        var prepared = tx.execute(status -> {
            var state = read(id, true);
            if (state.phase() != Phase.STARTED) return state;
            orders.prepare(orderId, state.units(), state.unitYen());
            if (inventory.hold(id, state.units())) return move(state, Phase.AWAITING_PAYMENT);
            orders.cancelUnpaid(orderId);
            return move(state, Phase.REJECTED_STOCK);
        });
        if (prepared.phase() != Phase.AWAITING_PAYMENT) return prepared;

        // No local transaction or stock lock is held during the network call.
        var outcome = orders.collect(orderId);
        return tx.execute(status -> {
            var state = read(id, true);
            if (state.phase() != Phase.AWAITING_PAYMENT) return state;
            if (outcome == CheckoutOrders.Payment.DECLINED) {
                inventory.release(id);
                return move(state, Phase.REJECTED_PAYMENT);
            }
            shipping.schedule(id);
            var completed = move(state, Phase.COMPLETE);
            events.publishEvent(new CheckoutCompleted(id));
            return completed;
        });
    }

    Checkout read(String id, boolean lock) {
        return db.sql("SELECT id, units, unit_yen, phase FROM checkouts WHERE id=?" + (lock ? " FOR UPDATE" : ""))
                .param(id).query((rs, n) -> new Checkout(rs.getString(1), rs.getInt(2), rs.getInt(3), Phase.valueOf(rs.getString(4))))
                .optional().orElseThrow(() -> new OrderFailure("unknown_checkout"));
    }

    private Checkout move(Checkout current, Phase phase) {
        db.sql("UPDATE checkouts SET phase=? WHERE id=?").params(phase.name(), current.id()).update();
        return new Checkout(current.id(), current.units(), current.unitYen(), phase);
    }
}
