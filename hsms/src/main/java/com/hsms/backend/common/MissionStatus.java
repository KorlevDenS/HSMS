package com.hsms.backend.common;

public enum MissionStatus {
        DRAFT,
        READY_FOR_RISK,
        RISK_ASSESSED,
        ACTIVE,
        RISK_CANCELLED,
        CANCELLED,
        COMPLETED_PENDING_CLOSE,
        LOST,
        CLOSED;

        public boolean preparing() {
            return this == DRAFT || this == READY_FOR_RISK || this == RISK_ASSESSED;
        }
    }
