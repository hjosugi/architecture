package designs.booking.internal;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;
import designs.booking.internal.ReserveSeats.*;

@Component
class JdbcBookings implements BookingPort {
    private final JdbcTemplate jdbc;
    private final BookingRows rows;
    private final TransactionTemplate tx;

    JdbcBookings(JdbcTemplate jdbc, BookingRows rows, TransactionTemplate tx) {
        this.jdbc = jdbc;
        this.rows = rows;
        this.tx = tx;
    }

    public Receipt reserveOnce(Command cmd, Decision decision) {
        return tx.execute(status -> {
            var slot = rows.slot(cmd.slot(), true);
            var previous = rows.previous(cmd);
            if (previous.isPresent()) return previous.get();
            int remaining = decision.remainingAfter(slot.remaining(), slot.groupLimit(), cmd.seats());
            jdbc.update("UPDATE slots SET remaining=? WHERE slot=?", remaining, cmd.slot());
            return rows.record(cmd, remaining);
        });
    }
}
