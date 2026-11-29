package designs.booking.internal;

class Rejected extends RuntimeException {
    Rejected(String code) {
        super(code);
    }
}
