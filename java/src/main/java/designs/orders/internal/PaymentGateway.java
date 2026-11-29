package designs.orders.internal;

interface PaymentGateway {
    enum Outcome { APPROVED, DECLINED }
    Outcome charge(String stableId, int totalYen);
}
