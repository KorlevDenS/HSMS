package com.hsms.backend.risk.service;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.common.*;
import com.hsms.backend.risk.model.*;
import com.hsms.backend.risk.repository.*;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import java.util.List;
import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class RiskUnitTests extends ServiceFixture {
    private final RiskScoreRepository scores = mock();
    private final RiskPolicyRepository policies = mock();
    private final RiskScoreService service = new RiskScoreService(access, audit, dto, policies, scores, meter);

    private RiskPolicy policy() {
        RiskPolicy p = new RiskPolicy();
        p.setWarningThreshold(50);
        p.setBlockThreshold(75);
        p.setVersion("1");
        p.setActive(true);
        return p;
    }

    @ParameterizedTest
    @CsvSource({"0,ALLOWED","49,ALLOWED","50,WARNING","74,WARNING","75,BLOCKING","100,BLOCKING"})
    void boundary(int score, DecisionZone zone) {
        assertThat(RiskScoreService.decisionZone(score, policy())).isEqualTo(zone);
        verifyNoInteractions(scores, audit);
    }

    @Test
    void assess() {
        mission.setStatus(MissionStatus.DRAFT);
        when(dto.activeRiskPolicyEntity()).thenReturn(policy());
        when(scores.saveAndFlush(any())).thenAnswer(call -> {
            RiskScore s = call.getArgument(0);
            s.setId(10L);
            assertThat(s.getPAttack()).isEqualTo(0.36);
            assertThat(s.getRiskScore()).isEqualTo(26);
            assertThat(s.getFactors()).hasSize(7);
            assertThat(s.getDecisionZone()).isEqualTo(DecisionZone.ALLOWED);
            return s;
        });
        when(dto.risk(10)).thenReturn(snapshot);
        assertThat(service.assessRisk("tester",1)).isSameAs(snapshot);
        verify(scores).saveAndFlush(any());
    }

    @Test
    void incomplete() {
        when(view.draftMissingFields()).thenReturn("title");
        assertThatThrownBy(() -> service.assessRisk("tester",1)).isInstanceOf(HsmsException.class);
        verifyNoInteractions(scores, audit);
    }

    @Test
    void updatePolicy() {
        RiskPolicy previous = policy();
        when(policies.findByActiveTrue()).thenReturn(List.of(previous));
        when(policies.saveAndFlush(any())).thenAnswer(call -> {
            RiskPolicy next = call.getArgument(0);
            next.setId(8L);
            return next;
        });
        service.updateRiskPolicy("tester", new RiskPolicyUpdateRequest("2",45,65,"v2","test","pass","CHOAM"));
        assertThat(previous.isActive()).isFalse();
        verify(policies).saveAndFlush(argThat(p -> p.isActive() && p.getBlockThreshold() == 65));
        verify(scores).invalidateOpenMissions();
    }

    @Test
    void stale() {
        RiskScore old = new RiskScore();
        when(scores.findByMissionIdAndStaleFalse(1L)).thenReturn(List.of(old));
        service.markRiskStaleAfterDomainChange("tester",1,"degraded");
        assertThat(old.isStale()).isTrue();
        assertThat(old.getStaleReason()).isEqualTo("degraded");
    }
}
