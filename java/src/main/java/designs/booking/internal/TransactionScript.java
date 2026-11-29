package designs.booking.internal;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.support.TransactionTemplate;
import designs.booking.internal.ReserveSeats.Command;
import designs.booking.internal.ReserveSeats.Receipt;

record TransactionScript(JdbcTemplate jdbc, BookingRows rows, TransactionTemplate tx) implements ReserveSeats {
    public Receipt handle(Command cmd) {
        return tx.execute(status -> {
            var slot = rows.slot(cmd.slot(), true);
            var previous = rows.previous(cmd);
            if (previous.isPresent()) return previous.get();
            if (cmd.seats() < 1 || cmd.seats() > slot.groupLimit()) throw new Rejected("invalid_group");
            int changed = jdbc.update("UPDATE slots SET remaining=remaining-? WHERE slot=? AND remaining>=?",
                    cmd.seats(), cmd.slot(), cmd.seats());
            if (changed == 0) throw new Rejected("sold_out");
            return rows.record(cmd, slot.remaining() - cmd.seats());
        });
    }
}
