package com.hsms.backend.simulation.service;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.common.*;
import com.hsms.backend.harvester.api.HarvesterApi;
import com.hsms.backend.mission.api.MissionApi;
import com.hsms.backend.security.api.SecurityApi;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import java.time.Instant;

import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class SimulationUnitTests extends ServiceFixture {
    @ParameterizedTest
    @CsvSource({"1,true,8","2,false,8","3,true,50"})
    void scenario(long zone, boolean alarm, int count) {
        MissionApi api = mock();
        HarvesterApi field = mock();
        SecurityApi hq = mock();
        var service = new DesertSimulationService(access,api,risk,field,hq);
        when(api.createMission(eq("tester"),any())).thenReturn(view);
        when(api.launchMission(eq("tester"),eq(1L),any())).thenReturn(view);
        when(risk.assessRisk("tester",1)).thenReturn(snapshot);
        var event = mock(TelemetryEventDto.class);
        when(field.submitTelemetry(eq("tester"),eq(1L),any())).thenReturn(new TelemetryResponse(9,FreshnessStatus.ACCEPTED,false,event));
        when(hq.submitAlarm(eq("tester"),eq(1L),any())).thenReturn(new AlarmResponse(8,7,"accepted",null));
        var result = service.runDesertScenario("tester",zone == 1 ? null : new DesertSimulationRequest(zone,1,1,
                count == 50 ? 100 : 0,Severity.HIGH,alarm));
        assertThat(result.telemetry()).hasSize(count);
        verify(api).recordRiskAssessment("tester",1,10,snapshot.calculatedAt());
        verify(field,times(count)).submitTelemetry(eq("tester"),eq(1L),argThat(t -> !t.eventTime().isAfter(Instant.now())));
        verify(hq,times(alarm ? 1 : 0)).classifyIncident(eq("tester"),eq(7L),any());
    }
}
