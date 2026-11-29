package designs.orders.internal;

import designs.orders.OrderFailure;

import java.util.function.UnaryOperator;
import designs.orders.OrderPaid;
import designs.orders.CheckoutOrders;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

@Component
class Orders implements CheckoutOrders {
    private final JdbcClient db;
    private final TransactionTemplate tx;
    private final PaymentGateway payments;
    private final ApplicationEventPublisher events;

    Orders(JdbcClient db, TransactionTemplate tx, PaymentGateway payments, ApplicationEventPublisher events) {
        this.db = db;
        this.tx = tx;
        this.payments = payments;
        this.events = events;
    }

    Order create(String id, int units, int unitYen) {
        if (units < 1 || units > 50 || unitYen < 1 || unitYen > 100000) throw new OrderFailure("invalid_order");
        try {
            db.sql("INSERT INTO workshop_orders VALUES (?, ?, ?, 'DRAFT')").params(id, units, unitYen).update();
        } catch (DuplicateKeyException duplicate) {
            var existing = load(id, false);
            if (existing.units() != units || existing.unitYen() != unitYen) throw new OrderFailure("key_conflict");
            return existing;
        }
        return new Order(id, units, unitYen, Order.State.DRAFT);
    }

    Order load(String id, boolean lock) {
        return db.sql("SELECT order_id, units, unit_yen, state FROM workshop_orders WHERE order_id=?" + (lock ? " FOR UPDATE" : ""))
                .param(id).query((rs, n) -> new Order(rs.getString(1), rs.getInt(2), rs.getInt(3), Order.State.valueOf(rs.getString(4))))
                .optional().orElseThrow(() -> new OrderFailure("unknown_order"));
    }

    Order transition(String id, UnaryOperator<Order> action) {
        return tx.execute(status -> {
            var before = load(id, true);
            var after = action.apply(before);
            if (before.state() == after.state()) return before;
            db.sql("UPDATE workshop_orders SET state=? WHERE order_id=?").params(after.state().name(), id).update();
            if (after.state() == Order.State.PAID) events.publishEvent(new OrderPaid(id, after.totalYen()));
            return after;
        });
    }

    Order pay(String id) {
        var pending = transition(id, Order::beginPayment);
        if (pending.state() != Order.State.PAYMENT_PENDING) return pending;
        var outcome = payments.charge(id, pending.totalYen());
        return transition(id, order -> order.settle(outcome));
    }

    public void prepare(String id, int units, int unitYen) {
        var order = create(id, units, unitYen);
        if (order.state() == Order.State.DRAFT) transition(id, Order::confirm);
    }

    public void cancelUnpaid(String id) { transition(id, Order::cancel); }

    public Payment collect(String id) {
        return pay(id).state() == Order.State.PAID ? Payment.PAID : Payment.DECLINED;
    }
}
