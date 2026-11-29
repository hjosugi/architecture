package designs.booking.internal;

import java.util.Map;
import java.util.regex.Pattern;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.*;
import designs.booking.internal.ReserveSeats.Command;
import designs.booking.internal.ReserveSeats.Receipt;

@RestController
class BookingHttp {
    private static final Pattern KEY = Pattern.compile("[A-Za-z0-9_-]{1,64}");
    private final BookingRows rows;
    private final ReserveSeats reserve;

    BookingHttp(BookingRows rows, ReserveSeats reserve) {
        this.rows = rows;
        this.reserve = reserve;
    }

    @GetMapping("/slots/{slot}")
    BookingRows.Slot availability(@PathVariable String slot) { return rows.slot(slot, false); }

    @PostMapping("/slots/{slot}/reservations")
    Receipt book(@PathVariable String slot, @RequestBody Map<String, Object> body) {
        if (body.size() != 2 || !(body.get("requestId") instanceof String key)
                || !KEY.matcher(key).matches() || !(body.get("seats") instanceof Integer seats)) {
            throw new Rejected("invalid_request");
        }
        return reserve.handle(new Command(slot, key, seats));
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    ResponseEntity<?> invalidJson() { return ResponseEntity.badRequest().body(Map.of("code", "invalid_request")); }

    @ExceptionHandler(Rejected.class)
    ResponseEntity<?> rejected(Rejected failure) {
        int status = switch (failure.getMessage()) {
            case "invalid_request" -> 400;
            case "unknown_slot" -> 404;
            case "invalid_group" -> 422;
            case "sold_out", "key_conflict" -> 409;
            default -> throw failure;
        };
        return ResponseEntity.status(status).body(Map.of("code", failure.getMessage()));
    }
}
