package designs.orders.internal;

import designs.orders.OrderFailure;

import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/orders")
class OrderHttp {
    record View(String orderId, String state, int totalYen) {
        static View of(Order order) { return new View(order.orderId(), order.state().name(), order.totalYen()); }
    }
    private final Orders orders;
    OrderHttp(Orders orders) { this.orders = orders; }

    @PutMapping("/{id}")
    View create(@PathVariable String id, @RequestBody Map<String, Object> body) {
        if (id.startsWith("co_") || !id.matches("[a-zA-Z0-9_-]{1,64}") || body.size() != 2
                || !(body.get("units") instanceof Integer units) || !(body.get("unitYen") instanceof Integer price))
            throw new OrderFailure("invalid_order");
        return View.of(orders.create(id, units, price));
    }
    @GetMapping("/{id}") View get(@PathVariable String id) { return View.of(orders.load(id, false)); }
    @PostMapping("/{id}/confirm") View confirm(@PathVariable String id) { editable(id); return View.of(orders.transition(id, Order::confirm)); }
    @PostMapping("/{id}/cancel") View cancel(@PathVariable String id) { editable(id); return View.of(orders.transition(id, Order::cancel)); }
    @PostMapping("/{id}/pay") View pay(@PathVariable String id) { editable(id); return View.of(orders.pay(id)); }

    private static void editable(String id) {
        if (id.startsWith("co_")) throw new OrderFailure("invalid_transition");
    }

    @ExceptionHandler(OrderFailure.class)
    ResponseEntity<?> failure(OrderFailure e) {
        int status = switch (e.getMessage()) {
            case "unknown_order" -> 404;
            case "invalid_order" -> 422;
            case "key_conflict", "invalid_transition" -> 409;
            case "payment_unconfirmed" -> 503;
            default -> throw e;
        };
        return ResponseEntity.status(status).body(Map.of("code", e.getMessage()));
    }
}
