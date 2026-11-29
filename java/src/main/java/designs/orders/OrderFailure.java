package designs.orders;

public class OrderFailure extends RuntimeException {
    public OrderFailure(String code) { super(code); }
}
