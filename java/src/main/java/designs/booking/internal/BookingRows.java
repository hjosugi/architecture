package designs.booking.internal;

import java.util.Optional;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import designs.booking.internal.ReserveSeats.Command;
import designs.booking.internal.ReserveSeats.Receipt;

@Component
class BookingRows {
    record Slot(String slot, int remaining, int groupLimit) {}
    private final JdbcTemplate jdbc;

    BookingRows(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    Slot slot(String slot, boolean lock) {
        String sql = "SELECT remaining, group_limit FROM slots WHERE slot=?" + (lock ? " FOR UPDATE" : "");
        return jdbc.query(sql, (rs, n) -> new Slot(slot, rs.getInt(1), rs.getInt(2)), slot)
                .stream().findFirst().orElseThrow(() -> new Rejected("unknown_slot"));
    }

    Optional<Receipt> previous(Command cmd) {
        var result = jdbc.query("SELECT seats, remaining_after FROM bookings WHERE slot=? AND request_id=?",
                (rs, n) -> new Receipt(cmd.slot(), cmd.requestId(), rs.getInt(1), rs.getInt(2)),
                cmd.slot(), cmd.requestId()).stream().findFirst();
        if (result.isPresent() && result.get().seats() != cmd.seats()) throw new Rejected("key_conflict");
        return result;
    }

    Receipt record(Command cmd, int remaining) {
        jdbc.update("INSERT INTO bookings(slot, request_id, seats, remaining_after) VALUES(?, ?, ?, ?)",
                cmd.slot(), cmd.requestId(), cmd.seats(), remaining);
        jdbc.update("INSERT INTO booking_outbox(slot, request_id, seats) VALUES(?, ?, ?)",
                cmd.slot(), cmd.requestId(), cmd.seats());
        return new Receipt(cmd.slot(), cmd.requestId(), cmd.seats(), remaining);
    }
}
