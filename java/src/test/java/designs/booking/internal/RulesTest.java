package designs.booking.internal;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class RulesTest {
    @Test
    void functionalDecisionReturnsAnExplicitResult() {
        assertEquals(new Rules.Reserved(0), Rules.decide(2, 2, 2));
        assertEquals(new Rules.Refused("sold_out"), Rules.decide(1, 2, 2));
        assertEquals(new Rules.Refused("invalid_group"), Rules.decide(6, 2, 3));
    }

    @Test
    void useCaseCanRunWithoutSpringOrDatabase() {
        ReserveSeats.BookingPort memory = (command, decision) -> new ReserveSeats.Receipt(
                command.slot(), command.requestId(), command.seats(), decision.remainingAfter(5, 2, command.seats()));
        var useCase = ReserveSeats.with(memory, Rules::functional);
        assertEquals(3, useCase.handle(new ReserveSeats.Command("studio", "demo", 2)).remaining());
    }
}
