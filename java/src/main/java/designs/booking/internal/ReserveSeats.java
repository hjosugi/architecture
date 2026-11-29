package designs.booking.internal;

interface ReserveSeats {
    record Command(String slot, String requestId, int seats) {}
    record Receipt(String slot, String requestId, int seats, int remaining) {}

    Receipt handle(Command command);

    interface Decision {
        int remainingAfter(int remaining, int limit, int seats);
    }

    interface BookingPort {
        Receipt reserveOnce(Command command, Decision decision);
    }

    static ReserveSeats with(BookingPort port, Decision decision) {
        return command -> port.reserveOnce(command, decision);
    }
}
