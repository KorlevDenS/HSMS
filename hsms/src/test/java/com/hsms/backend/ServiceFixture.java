package com.hsms.backend;

import com.hsms.backend.auth.model.HsmsUser;
import com.hsms.backend.common.*;
import com.hsms.backend.mission.model.Mission;
import com.hsms.backend.readmodel.HsmsDtoAssembler;
import com.hsms.backend.risk.api.RiskApi;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.BeforeEach;

import java.time.Instant;
import java.util.List;
import java.util.Set;

import static org.mockito.Mockito.*;

/** Each test owns a fresh object graph. No Spring, clock-dependent window or database. */
public abstract class ServiceFixture {
    protected final HsmsAccessService access = mock();
    protected final HsmsAuditService audit = mock();
    protected final HsmsDtoAssembler dto = mock();
    protected final SimpleMeterRegistry meter = new SimpleMeterRegistry();
    protected final HsmsUser actor = new HsmsUser();
    protected final Mission mission = new Mission();
    protected final MissionDto view = mock();
    protected final RiskSnapshotDto snapshot = mock();
    protected final RiskApi risk = mock();
    protected final Instant start = Instant.parse("2026-05-01T06:00:00Z");
    protected final List<RoutePointDto> route = List.of(new RoutePointDto(1, 21, 22), new RoutePointDto(2, 22, 23));

    @org.junit.jupiter.api.AfterEach
    void reportAuditWrites() {
        var writes = mockingDetails(audit).getInvocations().stream()
                .filter(call -> call.getMethod().getName().equals("record"))
                .map(call -> String.valueOf((Object) call.getArgument(1))).toList();
        System.out.println("HSMS-AUDIT " + writes.size() + " " + String.join(",", writes));
    }

    @BeforeEach
    void defaults() {
        actor.setId(5L);
        actor.setLogin("tester");
        when(access.requireAny(eq("tester"), any(RoleCode[].class))).thenReturn(actor);
        when(access.requireUser("tester")).thenReturn(actor);
        when(access.roles(actor)).thenReturn(Set.of(RoleCode.ROLE_ADMINISTRATOR));
        mission.setId(1L);
        mission.setRouteVersion(1);
        mission.setStatus(MissionStatus.ACTIVE);
        when(dto.lockMission(1)).thenReturn(mission);
        when(dto.missionEntity(1)).thenReturn(mission);
        when(dto.mission(1)).thenReturn(view);
        when(view.id()).thenReturn(1L);
        when(view.status()).thenAnswer(call -> mission.getStatus());
        when(view.crewId()).thenReturn(2L);
        when(view.harvesterId()).thenReturn(3L);
        when(view.zoneId()).thenReturn(4L);
        when(view.route()).thenReturn(route);
        when(view.routeVersion()).thenReturn(1);
        when(view.plannedStart()).thenReturn(start);
        when(view.plannedEnd()).thenReturn(start.plusSeconds(3600));
        when(view.actualStart()).thenReturn(start);
        when(dto.requireZone(4)).thenReturn(new MiningZoneDto(4,"A",0.4,"1,2",true));
        when(dto.requireHarvester(3)).thenReturn(new HarvesterDto(3,"H","STANDARD",ResourceStatus.READY,0.3,100));
        when(dto.requireCrew(2)).thenReturn(new CrewDto(2,"C",ResourceStatus.READY,"radio",3,"tester"));
        when(snapshot.riskScore()).thenReturn(50);
        when(snapshot.id()).thenReturn(10L);
        when(snapshot.policyVersion()).thenReturn("1");
        when(snapshot.validForRouteVersion()).thenReturn(1);
        when(dto.activeRiskPolicy()).thenReturn(new RiskPolicyDto(7,"1",50,75,"v1",start,"admin","","",""));
    }
}
