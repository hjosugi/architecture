package designs;

import java.time.Duration;
import designs.orders.OrderPaid;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.modulith.events.FailedEventPublications;
import org.springframework.modulith.events.ResubmissionOptions;
import org.springframework.transaction.support.TransactionTemplate;
import static org.awaitility.Awaitility.await;
import static org.junit.jupiter.api.Assertions.assertEquals;

@SpringBootTest(properties = "spring.datasource.url=jdbc:h2:mem:registry-test;DB_CLOSE_DELAY=-1")
class RegistryRecoveryTest {
    @Autowired JdbcTemplate db;
    @Autowired TransactionTemplate tx;
    @Autowired ApplicationEventPublisher publisher;
    @Autowired FailedEventPublications failures;

    @Test
    void replayUpdatesTheProjectionAfterItsFirstTransactionFails() {
        db.execute("ALTER TABLE paid_orders ADD CONSTRAINT blocked_test_row CHECK(order_id <> 'replay')");
        tx.executeWithoutResult(status -> publisher.publishEvent(new OrderPaid("replay", 700)));
        await().atMost(Duration.ofSeconds(12)).untilAsserted(() ->
                assertEquals(1, count("SELECT COUNT(*) FROM event_publication WHERE status='FAILED'")));
        assertEquals(0, count("SELECT COUNT(*) FROM paid_orders WHERE order_id='replay'"));
        db.execute("ALTER TABLE paid_orders DROP CONSTRAINT blocked_test_row");
        failures.resubmit(ResubmissionOptions.defaults().withMinAge(Duration.ZERO));
        await().atMost(Duration.ofSeconds(12)).untilAsserted(() -> {
            assertEquals(1, count("SELECT COUNT(*) FROM paid_orders WHERE order_id='replay' AND total_yen=700"));
            assertEquals(1, count("SELECT COUNT(*) FROM event_publication WHERE completion_date IS NOT NULL"));
        });
    }

    private int count(String sql) { return db.queryForObject(sql, Integer.class); }
}
