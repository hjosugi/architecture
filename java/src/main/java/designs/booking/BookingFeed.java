package designs.booking;

import java.util.List;

public interface BookingFeed {
    record SeatsReserved(long eventId, String slot, int seats) {}

    List<SeatsReserved> pending();
    void acknowledge(long eventId);
}
