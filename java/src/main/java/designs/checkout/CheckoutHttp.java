package designs.checkout;

import java.util.Map;
import designs.orders.OrderFailure;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/checkouts")
class CheckoutHttp {
    private final CheckoutProcess process;
    CheckoutHttp(CheckoutProcess process) { this.process = process; }

    @PutMapping("/{id}")
    CheckoutProcess.Checkout start(@PathVariable String id, @RequestBody Map<String, Object> body) {
        if (body.size() != 2 || !(body.get("units") instanceof Integer units) || !(body.get("unitYen") instanceof Integer price))
            throw new OrderFailure("invalid_order");
        return process.start(id, units, price);
    }

    @PostMapping("/{id}/resume")
    CheckoutProcess.Checkout resume(@PathVariable String id) { return process.resume(id); }

    @GetMapping("/{id}")
    CheckoutProcess.Checkout get(@PathVariable String id) { return process.read(id, false); }

    @ExceptionHandler(OrderFailure.class)
    ResponseEntity<?> failed(OrderFailure failure) {
        int status = switch (failure.getMessage()) {
            case "invalid_order" -> 422;
            case "key_conflict", "invalid_transition" -> 409;
            case "unknown_checkout", "unknown_order" -> 404;
            case "payment_unconfirmed" -> 503;
            default -> throw failure;
        };
        return ResponseEntity.status(status).body(Map.of("code", failure.getMessage()));
    }
}
