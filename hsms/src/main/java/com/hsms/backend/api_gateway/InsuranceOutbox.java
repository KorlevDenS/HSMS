package com.hsms.backend.api_gateway;

import com.hsms.backend.common.InsuranceCaseOpenRequest;

public interface InsuranceOutbox {
    void recordDecision(InsuranceCaseOpenRequest event);
    void send(long missionId);
}
