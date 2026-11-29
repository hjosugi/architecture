package designs.booking.internal;

import java.util.List;
import designs.booking.BookingFeed;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
class JdbcFeed implements BookingFeed {
    private final JdbcTemplate jdbc;

    JdbcFeed(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public List<SeatsReserved> pending() {
        return jdbc.query("SELECT event_id, slot, seats FROM booking_outbox "
                        + "WHERE delivered=FALSE ORDER BY event_id LIMIT 100",
                (rs, n) -> new SeatsReserved(rs.getLong(1), rs.getString(2), rs.getInt(3)));
    }

    public void acknowledge(long id) { jdbc.update("UPDATE booking_outbox SET delivered=TRUE WHERE event_id=?", id); }
}
