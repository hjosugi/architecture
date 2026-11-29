package designs.orders.internal;

import designs.orders.OrderFailure;

import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Component
class HttpPayments implements PaymentGateway {
    record Reply(String orderId, int totalYen, Outcome status) {}
    private final RestClient client;

    HttpPayments(@Value("${payments.base}") String base) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(2000);
        factory.setReadTimeout(3000);
        client = RestClient.builder().baseUrl(base).requestFactory(factory).build();
    }

    public Outcome charge(String stableId, int totalYen) {
        try {
            var reply = client.put().uri("/charges/{id}", stableId).body(Map.of("totalYen", totalYen))
                    .retrieve().body(Reply.class);
            if (reply == null || !stableId.equals(reply.orderId()) || reply.totalYen() != totalYen || reply.status() == null)
                throw new OrderFailure("payment_unconfirmed");
            return reply.status();
        } catch (RestClientException failure) {
            throw new OrderFailure("payment_unconfirmed");
        }
    }
}
