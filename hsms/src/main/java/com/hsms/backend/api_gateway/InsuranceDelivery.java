package com.hsms.backend.api_gateway;

import com.hsms.backend.common.InsuranceCaseOpenRequest;
import com.hsms.backend.insurance.api.InsuranceApi;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcOperations;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionOperations;
import tools.jackson.databind.ObjectMapper;

/** A mission has exactly one final decision. Retry its immutable snapshot, never the decision. */
@Service
public class InsuranceDelivery implements InsuranceOutbox {
    private static final Logger log = LoggerFactory.getLogger(InsuranceDelivery.class);
    private final JdbcOperations jdbc;
    private final TransactionOperations transactions;
    private final tools.jackson.databind.ObjectWriter writer;
    private final tools.jackson.databind.ObjectReader reader;
    private final InsuranceApi insurance;

    public InsuranceDelivery(JdbcOperations jdbc, TransactionOperations transactions, ObjectMapper json, InsuranceApi insurance) {
        this.jdbc = jdbc;
        this.transactions = transactions;
        this.writer = json.writerFor(InsuranceCaseOpenRequest.class);
        this.reader = json.readerFor(InsuranceCaseOpenRequest.class);
        this.insurance = insurance;
    }

    @Transactional(propagation = Propagation.MANDATORY)
    public void recordDecision(InsuranceCaseOpenRequest event) {
        jdbc.update("INSERT INTO insurance_delivery(mission_id, payload) VALUES (?, ?)",
                event.missionId(), writer.writeValueAsString(event));
    }

    @Scheduled(fixedDelayString = "${hsms.insurance-retry-ms:15000}")
    public void retryPending() {
        jdbc.queryForList("SELECT mission_id FROM insurance_delivery WHERE delivered_at IS NULL ORDER BY created_at",
                Long.class).forEach(this::send);
    }

    public void send(long missionId) {
        try {
            transactions.executeWithoutResult(tx -> {
                var rows = jdbc.queryForList(
                        "SELECT payload FROM insurance_delivery WHERE mission_id=? AND delivered_at IS NULL FOR UPDATE",
                        String.class, missionId);
                if (rows.isEmpty()) return;
                InsuranceCaseOpenRequest event = reader.readValue(rows.get(0));
                insurance.openInsuranceCase(event.decisionBy(), event);
                jdbc.update("UPDATE insurance_delivery SET delivered_at=CURRENT_TIMESTAMP WHERE mission_id=?", missionId);
            });
        } catch (RuntimeException error) {
            log.warn("Insurance delivery deferred for mission {}", missionId, error);
        }
    }
}
