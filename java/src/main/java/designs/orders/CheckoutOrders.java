package designs.orders;

public interface CheckoutOrders {
    enum Payment { PAID, DECLINED }
    void prepare(String id, int units, int unitYen);
    void cancelUnpaid(String id);
    Payment collect(String id);
}
