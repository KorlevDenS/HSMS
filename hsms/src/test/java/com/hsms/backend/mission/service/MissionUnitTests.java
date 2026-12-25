package com.hsms.backend.mission.service;
import com.hsms.backend.harvester.repository.MissionReportRepository;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.common.*;
import com.hsms.backend.harvester.api.HarvesterApi;
import com.hsms.backend.harvester.model.*;
import com.hsms.backend.mission.model.*;
import com.hsms.backend.mission.repository.*;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;
import java.util.Optional;
import java.math.BigDecimal;

import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class MissionUnitTests extends ServiceFixture {
    private final MissionRepository missions = mock();
    private final MissionPlanRepository plans = mock();
    private final MissionReportRepository reports = mock();
    private final MissionService service = new MissionService(access,audit,dto,missions,plans,reports,meter,mock(HarvesterApi.class));

    private void ready() {
        Harvester h = new Harvester();
        h.setId(3L);
        h.setStatus(ResourceStatus.READY);
        Crew c = new Crew();
        c.setId(2L);
        c.setStatus(ResourceStatus.READY);
        mission.setHarvester(h);
        mission.setCrew(c);
        mission.setStatus(MissionStatus.RISK_ASSESSED);
        when(dto.latestRisk(1)).thenReturn(Optional.of(snapshot));
    }

    @ParameterizedTest
    @CsvSource({"ALLOWED,false,ok,false,true","WARNING,true,ok,false,true","WARNING,false,ok,false,false",
            "WARNING,true,' ',false,false","BLOCKING,true,ok,false,false","ALLOWED,true,ok,true,false"})
    void launch(DecisionZone zone, boolean confirm, String reason, boolean stale, boolean allowed) {
        ready();
        when(snapshot.decisionZone()).thenReturn(zone);
        when(snapshot.stale()).thenReturn(stale);
        var request = new LaunchRequest(confirm, reason);
        if (allowed) {
            service.launchMission("tester",1,request);
            assertThat(mission.getStatus()).isEqualTo(MissionStatus.ACTIVE);
            assertThat(mission.getCrew().getStatus()).isEqualTo(ResourceStatus.BUSY);
            verify(plans).save(argThat(p -> p.getMissionId() == 1 && p.getPublishedAt() != null));
        } else {
            assertThatThrownBy(() -> service.launchMission("tester",1,request)).isInstanceOf(HsmsException.class);
            assertThat(mission.getStatus()).isEqualTo(MissionStatus.RISK_ASSESSED);
            assertThat(mission.getCrew().getStatus()).isEqualTo(ResourceStatus.READY);
            verifyNoInteractions(plans, audit);
        }
    }

    @ParameterizedTest
    @ValueSource(booleans={true,false})
    void draft(boolean complete) {
        var request = new MissionCreateRequest();
        if (complete) {
            request.setTitle("test");
            request.setCrewId(2L);
            request.setHarvesterId(3L);
            request.setZoneId(4L);
            request.setRoute(route);
            request.setPlannedStart(start);
            request.setPlannedEnd(start.plusSeconds(60));
        }
        when(missions.save(any())).thenAnswer(call -> {
            Mission saved = call.getArgument(0);
            saved.setId(1L);
            return saved;
        });
        service.createMission("tester", request);
        verify(missions).save(argThat(m -> m.getStatus() == MissionStatus.DRAFT
                && (m.getDraftMissingFields() == null) == complete && m.getRoute().size() == (complete ? 2 : 0)));
    }

    @Test
    void report() {
        when(reports.saveAndFlush(any())).thenAnswer(call -> {
            MissionReport r = call.getArgument(0);
            r.setId(20L);
            return r;
        });
        service.submitMissionReport("tester",1,new MissionReportRequest(start.minusSeconds(30), start.plusSeconds(60),
                BigDecimal.ZERO,"READY","Нет"));
        assertThat(mission.getStatus()).isEqualTo(MissionStatus.COMPLETED_PENDING_CLOSE);
        verify(reports).saveAndFlush(argThat(r -> start.equals(r.getActualStart()) && r.getMissionId() == 1));
    }

    @Test
    void incompleteReport() {
        assertThatThrownBy(() -> service.submitMissionReport("tester",1,new MissionReportRequest(null,null,
                BigDecimal.valueOf(-1), "",""))).isInstanceOf(HsmsException.class);
        assertThat(mission.getStatus()).isEqualTo(MissionStatus.ACTIVE);
        verifyNoInteractions(reports,audit);
    }

    @Test
    void cancel() {
        ready();
        service.riskCancelMission("tester",1,new RiskCancelRequest("risk"));
        assertThat(mission.getStatus()).isEqualTo(MissionStatus.RISK_CANCELLED);
        assertThat(mission.getCloseReason()).isEqualTo("risk");
        verify(missions).saveAndFlush(mission);
    }

    @ParameterizedTest
    @EnumSource(value=MissionStatus.class,names={"CLOSED","CANCELLED","LOST"})
    void close(MissionStatus status) {
        ready();
        mission.setStatus(MissionStatus.COMPLETED_PENDING_CLOSE);
        mission.getHarvester().setStatus(ResourceStatus.BUSY);
        mission.getCrew().setStatus(ResourceStatus.BUSY);
        when(view.report()).thenReturn(new MissionReportDto(10,1,start,start.plusSeconds(60), BigDecimal.ONE,"READY","Нет","crew",start));
        service.closeMission("tester",1,new MissionCloseRequest(status,"test"));
        verify(missions).saveAndFlush(mission);
        assertThat(mission.getStatus()).isEqualTo(status);
        assertThat(mission.getCrew().getStatus()).isEqualTo(ResourceStatus.READY);
        assertThat(mission.getHarvester().getStatus()).isEqualTo(status == MissionStatus.LOST ? ResourceStatus.LOST : ResourceStatus.READY);
    }

    @Test
    void missingReport() {
        assertThatThrownBy(() -> service.closeMission("tester",1,new MissionCloseRequest(MissionStatus.LOST,"lost")))
                .isInstanceOf(HsmsException.class);
        assertThat(mission.getStatus()).isEqualTo(MissionStatus.ACTIVE);
        verifyNoInteractions(missions,audit);
    }

    @Test
    void editDraft() {
        ready();
        MissionPatchRequest patch = new MissionPatchRequest();
        patch.setTitle("Changed");
        patch.setRoute(route);
        patch.setZoneId(4L);
        patch.setPlannedStart(start);
        patch.setPlannedEnd(start.plusSeconds(60));
        service.updateMission("tester",1,patch);
        assertThat(mission.getRoute()).hasSize(2);
        assertThat(mission.getRouteVersion()).isEqualTo(2);
        assertThat(mission.getRiskReviewRequiredAt()).isNotNull();
        assertThat(mission.getStatus()).isEqualTo(MissionStatus.READY_FOR_RISK);
        verify(missions).saveAndFlush(mission);
    }

    @Test
    void recordRisk() {
        ready();
        mission.setStatus(MissionStatus.DRAFT);
        service.recordRiskAssessment("tester",1,10,start);
        assertThat(mission.getRiskSnapshotId()).isEqualTo(10L);
        assertThat(mission.getStatus()).isEqualTo(MissionStatus.RISK_ASSESSED);
    }

    @Test
    void acknowledge() {
        var plan = new MissionPlan();
        plan.setId(11L);
        when(dto.plan(1)).thenReturn(Optional.of(new MissionPlanDto(11,1,1,"contact",start,null,null)));
        when(plans.findById(11L)).thenReturn(Optional.of(plan));
        service.acknowledgePlan("tester",1);
        assertThat(plan.getAcknowledgedBy()).isEqualTo("tester");
        assertThat(plan.getAcknowledgedAt()).isNotNull();
        verify(audit).record(eq(actor),eq("MISSION_PLAN_ACKNOWLEDGED"),eq("mission_plan"),eq(11L),eq(1L),anyMap());
    }
}
