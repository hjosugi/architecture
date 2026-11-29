package designs.booking.internal;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.support.TransactionTemplate;

@Configuration(proxyBeanMethods = false)
class BookingConfiguration {
    @Bean
    ReserveSeats reserveSeats(@Value("${booking.style}") String style, JdbcBookings store,
            JdbcTemplate jdbc, BookingRows rows, TransactionTemplate tx) {
        return switch (style) {
            case "script" -> new TransactionScript(jdbc, rows, tx);
            case "lite" -> command -> store.reserveOnce(command, Rules::lite);
            case "aggregate" -> ReserveSeats.with(store, Rules::aggregate);
            case "functional" -> ReserveSeats.with(store, Rules::functional);
            default -> throw new IllegalArgumentException("Unknown BOOKING_STYLE: " + style);
        };
    }
}
