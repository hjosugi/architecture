package designs.reporting;

import java.util.Map;
import designs.booking.BookingFeed;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

@RestController
class SeatReports {
    private final BookingFeed feed;
    private final JdbcTemplate jdbc;

    SeatReports(BookingFeed feed, JdbcTemplate jdbc) {
        this.feed = feed;
        this.jdbc = jdbc;
    }

    @PostMapping("/reports/refresh")
    Map<String, Integer> refresh() {
        var events = feed.pending();
        for (var event : events) {
            jdbc.update("MERGE INTO report_entries(event_id, slot, seats) KEY(event_id) VALUES(?, ?, ?)",
                    event.eventId(), event.slot(), event.seats());
            feed.acknowledge(event.eventId());
        }
        return Map.of("examined", events.size());
    }

    @GetMapping("/reports/{slot}")
    Map<String, Object> total(@PathVariable String slot) {
        var total = jdbc.queryForObject("SELECT COALESCE(SUM(seats), 0) FROM report_entries WHERE slot=?", Long.class, slot);
        return Map.of("slot", slot, "booked", total);
    }
}
