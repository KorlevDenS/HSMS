ALTER TABLE incident ADD COLUMN first_decision_at TIMESTAMP WITH TIME ZONE;
UPDATE incident SET first_decision_at = (
    SELECT MIN(a.created_at) FROM audit_event a
    WHERE a.object_type = 'incident' AND a.object_id = incident.id
      AND a.action = 'INCIDENT_CLASSIFIED'
);
CREATE TABLE insurance_delivery (
    mission_id BIGINT PRIMARY KEY REFERENCES mission(id),
    payload TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    delivered_at TIMESTAMP WITH TIME ZONE
);
CREATE INDEX idx_incident_first_decision ON incident(first_decision_at);
CREATE INDEX idx_mission_created_at ON mission(created_at);
