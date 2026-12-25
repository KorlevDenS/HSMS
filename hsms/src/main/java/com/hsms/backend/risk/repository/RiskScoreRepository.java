package com.hsms.backend.risk.repository;

import com.hsms.backend.risk.model.RiskScore;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface RiskScoreRepository extends JpaRepository<RiskScore, Long> {
    @org.springframework.data.jpa.repository.Modifying
    @org.springframework.data.jpa.repository.Query("""
            update RiskScore r set r.stale = true, r.staleReason = 'Пороги риска изменились'
            where r.stale = false and r.missionId in
              (select m.id from Mission m where m.closedAt is null)
            """)
    int invalidateOpenMissions();

    @org.springframework.data.jpa.repository.Query("""
            select r from RiskScore r left join fetch r.factors
            where not exists (select s.id from RiskScore s where s.missionId = r.missionId
              and (s.calculatedAt > r.calculatedAt or (s.calculatedAt = r.calculatedAt and s.id > r.id)))
            """)
    List<RiskScore> latestPerMission();

    Optional<RiskScore> findFirstByMissionIdOrderByCalculatedAtDescIdDesc(Long missionId);

    List<RiskScore> findByMissionIdOrderByCalculatedAtDescIdDesc(Long missionId);

    List<RiskScore> findByMissionIdAndStaleFalse(Long missionId);
}
