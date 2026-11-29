package designs.tickets.cancel;

import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/ticket-orders")
class TicketCancellationHttp {
    private final CancelTicketOrder cancel;

    TicketCancellationHttp(CancelTicketOrder cancel) { this.cancel = cancel; }

    @PostMapping("/{id}/cancel")
    CancelTicketOrder.Receipt cancel(@PathVariable String id) { return cancel.execute(id); }

    @ExceptionHandler(CancelTicketOrder.Refused.class)
    ResponseEntity<?> refused(CancelTicketOrder.Refused refusal) {
        var code = refusal.getMessage();
        return ResponseEntity.status(code.equals("unknown_order") ? 404 : 409).body(Map.of("code", code));
    }
}
