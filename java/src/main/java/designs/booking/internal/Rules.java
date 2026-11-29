package designs.booking.internal;

final class Rules {
    static int lite(int remaining, int limit, int seats) {
        if (seats < 1 || seats > limit) throw new Rejected("invalid_group");
        if (seats > remaining) throw new Rejected("sold_out");
        return remaining - seats;
    }

    static final class WorkshopSlot {
        private int remaining;
        private final int limit;

        WorkshopSlot(int remaining, int limit) {
            this.remaining = remaining;
            this.limit = limit;
        }

        void reserve(int seats) {
            if (seats < 1 || seats > limit) throw new Rejected("invalid_group");
            if (seats > remaining) throw new Rejected("sold_out");
            remaining -= seats;
        }
    }

    static int aggregate(int remaining, int limit, int seats) {
        var slot = new WorkshopSlot(remaining, limit);
        slot.reserve(seats);
        return slot.remaining;
    }

    sealed interface Outcome permits Reserved, Refused {}
    record Reserved(int remaining) implements Outcome {}
    record Refused(String reason) implements Outcome {}

    record GroupSize(int seats) {
        GroupSize {
            if (seats < 1) throw new IllegalArgumentException("Group size must be positive");
        }
    }

    static Outcome allocate(int remaining, GroupSize group) {
        if (group.seats() > remaining) return new Refused("sold_out");
        return new Reserved(remaining - group.seats());
    }

    static Outcome decide(int remaining, int limit, int seats) {
        if (seats < 1 || seats > limit) return new Refused("invalid_group");
        return allocate(remaining, new GroupSize(seats));
    }

    static int functional(int remaining, int limit, int seats) {
        return switch (decide(remaining, limit, seats)) {
            case Reserved result -> result.remaining();
            case Refused failure -> throw new Rejected(failure.reason());
        };
    }
}
