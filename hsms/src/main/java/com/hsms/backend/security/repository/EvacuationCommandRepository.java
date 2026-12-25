package com.hsms.backend.security.repository;

import com.hsms.backend.common.EvacuationStatus;
import com.hsms.backend.security.model.EvacuationCommand;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.Instant;
import java.util.Collection;
import java.util.List;

public interface EvacuationCommandRepository extends JpaRepository<EvacuationCommand, Long> {
    @org.springframework.data.jpa.repository.Lock(jakarta.persistence.LockModeType.PESSIMISTIC_WRITE)
    List<EvacuationCommand> findByStatusInAndExpiresAtBefore(Collection<EvacuationStatus> statuses, Instant expiresAt);
}
